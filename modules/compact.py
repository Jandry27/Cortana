# ============================================================
# CORTANA JARVIS - modules/compact.py
# Motor de Compactación de Contexto
# Porteado del sistema AutoCompact + ReactiveCompact de Claurst
# ============================================================

import logging
from openai import OpenAI
from config.settings import (
    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL,
    AUTO_COMPACT_THRESHOLD, CONTEXT_WINDOW_TOKENS
)

logger = logging.getLogger("cortana.compact")

# ---- CONSTANTES (espejeadas del sistema TypeScript original) ----
KEEP_RECENT_MESSAGES = 10   # Mensajes recientes a preservar
MAX_FAILURES = 3            # Máximo de fallos antes de desactivar

# ---- ESTADO ----
class CompactState:
    compaction_count = 0
    consecutive_failures = 0
    disabled = False

    @classmethod
    def on_success(cls):
        cls.compaction_count += 1
        cls.consecutive_failures = 0

    @classmethod
    def on_failure(cls):
        cls.consecutive_failures += 1
        if cls.consecutive_failures >= MAX_FAILURES:
            logger.warning("Auto-compact desactivado por demasiados fallos consecutivos.")
            cls.disabled = True


# ---- PROMPT DE COMPACTACIÓN ----
# Porteado directamente del prompt.ts de Claurst (9 secciones estructuradas)
COMPACT_PROMPT = """CRITICAL: Respond with TEXT ONLY. Do NOT call any tools.

Tu tarea es crear un resumen detallado de la conversación hasta ahora, prestando especial atención
a las solicitudes explícitas del usuario y tus acciones previas.

El resumen debe capturar detalles técnicos, patrones de código y decisiones arquitectónicas
que serían esenciales para continuar el trabajo sin perder contexto.

Antes de dar tu resumen final, organiza tus pensamientos en un bloque <analysis> para asegurar
que cubres todos los puntos necesarios. En tu análisis:

1. Analiza cronológicamente cada mensaje de la conversación. Para cada sección identifica:
   - Las solicitudes explícitas del usuario
   - Tu enfoque para resolver cada solicitud
   - Decisiones clave, conceptos técnicos y patrones de código
   - Detalles específicos: nombres de archivo, snippets de código, firmas de funciones, ediciones
   - Errores encontrados y cómo los solucionaste
   - Feedback específico del usuario (especialmente cuando te dijo que hicieras algo diferente)
2. Verifica la precisión técnica y completitud.

Tu resumen debe incluir estas secciones:

1. Solicitud Principal: Captura TODAS las solicitudes del usuario en detalle
2. Conceptos Técnicos Clave: Lista todas las tecnologías, frameworks y conceptos discutidos
3. Archivos y Código: Enumera archivos examinados/modificados/creados con snippets importantes
4. Errores y Correcciones: Lista TODOS los errores encontrados y cómo se resolvieron
5. Resolución de Problemas: Documenta problemas resueltos y trabajo en curso
6. Mensajes del Usuario: Lista TODOS los mensajes del usuario que NO son resultados de herramientas
7. Tareas Pendientes: Lista tareas que se te pidió hacer explícitamente y aún no están hechas
8. Trabajo Actual: Describe EXACTAMENTE en qué se estaba trabajando justo antes de este resumen
9. Siguiente Paso (Opcional): El próximo paso que tomarás, solo si está directamente alineado con la solicitud más reciente del usuario

Formato:

<analysis>
[Tu proceso de pensamiento]
</analysis>

<summary>
1. Solicitud Principal:
   [Descripción detallada]

2. Conceptos Técnicos Clave:
   - [Concepto 1]
   - [Concepto 2]

3. Archivos y Código:
   - [Archivo 1]: [Resumen + snippets]

4. Errores y Correcciones:
   - [Error 1]: [Solución]

5. Resolución de Problemas:
   [Descripción]

6. Mensajes del Usuario:
   - [Mensaje 1]

7. Tareas Pendientes:
   - [Tarea 1]

8. Trabajo Actual:
   [Descripción precisa]

9. Siguiente Paso:
   [Paso siguiente]
</summary>
"""


def estimar_tokens(historial: list) -> int:
    """
    Estimación rápida de tokens: caracteres / 4, con padding de 4/3.
    Misma heurística que Claurst: chars / 4 * 4/3.
    """
    total_chars = 0
    for msg in historial:
        if isinstance(msg, dict):
            contenido = msg.get("content", "")
            if isinstance(contenido, str):
                total_chars += len(contenido)
        else:
            # Si es un objeto ChatCompletionMessage
            contenido = getattr(msg, "content", "") or ""
            total_chars += len(contenido)
            # Tool calls también consumen tokens
            tool_calls = getattr(msg, "tool_calls", None)
            if tool_calls:
                for tc in tool_calls:
                    total_chars += len(str(tc.function.arguments or ""))
    return (total_chars // 4) * 4 // 3


def necesita_compactar(historial: list) -> bool:
    """
    Verifica si el historial necesita compactación.
    Umbral: AUTO_COMPACT_THRESHOLD (90%) del CONTEXT_WINDOW_TOKENS.
    """
    if CompactState.disabled:
        return False
    tokens = estimar_tokens(historial)
    threshold = int(CONTEXT_WINDOW_TOKENS * AUTO_COMPACT_THRESHOLD)
    return tokens >= threshold


def formatear_resumen(raw: str) -> str:
    """
    Limpia el resumen crudo: elimina <analysis>, extrae <summary>.
    Espejeado de formatCompactSummary de Claurst.
    """
    resultado = raw

    # Eliminar bloque <analysis>
    if "<analysis>" in resultado and "</analysis>" in resultado:
        start = resultado.find("<analysis>")
        end = resultado.find("</analysis>") + len("</analysis>")
        resultado = resultado[:start] + resultado[end:]

    # Extraer contenido de <summary>
    if "<summary>" in resultado and "</summary>" in resultado:
        start = resultado.find("<summary>") + len("<summary>")
        end = resultado.find("</summary>")
        resultado = "Resumen:\n" + resultado[start:end].strip()

    return resultado.strip()


def compactar_historial(historial: list) -> list:
    """
    Compacta el historial de conversación:
    1. Toma todo excepto los últimos KEEP_RECENT_MESSAGES mensajes
    2. Lo envía al LLM para generar un resumen estructurado
    3. Reemplaza el inicio con [system_prompt, resumen, mensajes_recientes]
    
    Returns:
        Nuevo historial compactado
    """
    total = len(historial)

    if total <= KEEP_RECENT_MESSAGES + 2:
        logger.info("Historial demasiado corto para compactar.")
        return historial

    # Separar: system prompt + cabeza (a resumir) + cola (a preservar)
    system_msg = historial[0]  # System prompt siempre se mantiene
    split_at = total - KEEP_RECENT_MESSAGES
    head = historial[1:split_at]     # Lo que se va a resumir
    tail = historial[split_at:]      # Lo que se preserva
    
    # ---- CORRECCIÓN: Asegurar integridad de tool_calls/tool messages ----
    # Primero, identificar todos los tool_call_ids en mensajes tool del tail
    tool_call_ids_in_tail = set()
    tool_messages_by_id = {}
    
    for i, msg in enumerate(tail):
        role = msg.get("role") if isinstance(msg, dict) else getattr(msg, "role", None)
        if role == "tool":
            tool_call_id = msg.get("tool_call_id") if isinstance(msg, dict) else getattr(msg, "tool_call_id", None)
            if tool_call_id:
                tool_call_ids_in_tail.add(tool_call_id)
                tool_messages_by_id[tool_call_id] = (i, msg)
    
    # Identificar todos los assistant messages con tool_calls en el tail
    assistant_messages_with_tool_calls = []
    for i, msg in enumerate(tail):
        role = msg.get("role") if isinstance(msg, dict) else getattr(msg, "role", None)
        if role == "assistant":
            tool_calls = msg.get("tool_calls") if isinstance(msg, dict) else getattr(msg, "tool_calls", None)
            if tool_calls:
                standardized_tc = []
                for tc in tool_calls:
                    if isinstance(tc, dict):
                        standardized_tc.append({"id": tc.get("id")})
                    else:
                        standardized_tc.append({"id": getattr(tc, "id", None)})
                assistant_messages_with_tool_calls.append((i, msg, standardized_tc))
    
    # Caso 1: Para cada tool_call_id en el tail, verificar si su assistant está en el tail
    messages_to_move_to_head = []
    processed_assistants = set()
    
    for tool_call_id in tool_call_ids_in_tail:
        assistant_found = False
        assistant_idx = -1
        
        # Buscar assistant message con este tool_call_id en el tail
        for i, msg, tool_calls in assistant_messages_with_tool_calls:
            if any(tc.get("id") == tool_call_id for tc in tool_calls):
                assistant_found = True
                assistant_idx = i
                processed_assistants.add(i)
                break
        
        # Si no se encuentra el assistant en el tail, mover el tool message al head
        if not assistant_found:
            if tool_call_id in tool_messages_by_id:
                idx, tool_msg = tool_messages_by_id[tool_call_id]
                messages_to_move_to_head.append(("tool", idx, tool_msg))
    
    # Caso 2: Para cada assistant con tool_calls en el tail, verificar si TODOS sus tool_calls
    # tienen tool messages correspondientes en el tail
    for i, msg, tool_calls in assistant_messages_with_tool_calls:
        if i in processed_assistants:
            continue
            
        all_tool_calls_have_responses = True
        for tc in tool_calls:
            tool_call_id = tc.get("id")
            if tool_call_id not in tool_call_ids_in_tail:
                all_tool_calls_have_responses = False
                break
        
        # Si algún tool_call no tiene su tool message en el tail, mover el assistant al head
        if not all_tool_calls_have_responses:
            messages_to_move_to_head.append(("assistant", i, msg))
            processed_assistants.add(i)
            
            # También mover cualquier tool message relacionado que pueda estar en el tail
            for tc in tool_calls:
                tool_call_id = tc.get("id")
                if tool_call_id in tool_messages_by_id:
                    idx, tool_msg = tool_messages_by_id[tool_call_id]
                    if ("tool", idx, tool_msg) not in messages_to_move_to_head:
                        messages_to_move_to_head.append(("tool", idx, tool_msg))
    
    # Mover mensajes del tail al head (empezando desde los índices más altos)
    messages_to_move_to_head.sort(key=lambda x: x[1], reverse=True)
    
    for msg_type, idx, msg in messages_to_move_to_head:
        if idx < len(tail):
            tail.pop(idx)
            head.append(msg)
            logger.debug(f"Moviendo mensaje {msg_type} al head para mantener integridad de tool_calls")
    
    # Re-indexar después de mover mensajes
    split_at = len(historial) - len(tail)
    head = historial[1:split_at]
    tail = historial[split_at:]

    # Función auxiliar para obtener nombre de herramienta desde tool_call_id
    def obtener_nombre_herramienta(tool_call_id, historial_completo):
        """Busca el nombre de la herramienta a partir del tool_call_id en el historial."""
        for msg in historial_completo:
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                tool_calls = msg.get("tool_calls")
                if tool_calls:
                    for tc in tool_calls:
                        if tc.get("id") == tool_call_id:
                            function = tc.get("function", {})
                            return function.get("name", "herramienta")
            elif hasattr(msg, 'role') and msg.role == "assistant" and getattr(msg, 'tool_calls', None):
                for tc in msg.tool_calls:
                    if tc.id == tool_call_id:
                        return tc.function.name
        return "herramienta"
    
    # Construir transcripción del head para el resumen
    transcripcion = ""
    for msg in head:
        if isinstance(msg, dict):
            role = msg.get("role", "?")
            content = msg.get("content", "")
            # Para mensajes tool, incluir solo información básica
            if role == "tool":
                tool_call_id = msg.get("tool_call_id")
                tool_name = obtener_nombre_herramienta(tool_call_id, historial) if tool_call_id else "herramienta"
                content_preview = content[:200] + "..." if len(content) > 200 else content
                transcripcion += f"[Herramienta {tool_name}]: {content_preview}\n\n"
                continue
        else:
            role = getattr(msg, "role", "?")
            content = getattr(msg, "content", "") or ""

        if isinstance(content, str) and content.strip():
            label = "Humano" if role == "user" else "Asistente" if role == "assistant" else role
            transcripcion += f"{label}: {content}\n\n"

    # Generar resumen via LLM
    try:
        cliente = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)

        prompt_final = (
            f"{COMPACT_PROMPT}\n\n"
            f"<conversation_to_summarize mensajes_originales=\"{len(head)}\">\n"
            f"{transcripcion}\n"
            f"</conversation_to_summarize>"
        )

        respuesta = cliente.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "Eres un asistente que crea resúmenes concisos pero completos de conversaciones. Preserva todos los detalles técnicos, nombres de archivo, snippets de código y decisiones."},
                {"role": "user", "content": prompt_final}
            ],
            temperature=0.3,
            max_tokens=4000,
        )

        resumen_raw = respuesta.choices[0].message.content.strip()
        resumen = formatear_resumen(resumen_raw)

        # Construir nuevo historial compactado
        compact_notice = {
            "role": "user",
            "content": (
                f"[CONTEXTO COMPACTADO] Esta sesión continúa de una conversación previa que se quedó sin contexto. "
                f"El resumen a continuación cubre la porción anterior ({len(head)} mensajes originales).\n\n{resumen}"
            )
        }

        nuevo_historial = [system_msg, compact_notice] + tail

        CompactState.on_success()
        logger.info(f"Compactación exitosa: {total} → {len(nuevo_historial)} mensajes")
        print(f"[Cortana-Compact] Contexto compactado: {total} → {len(nuevo_historial)} mensajes")
        return nuevo_historial

    except Exception as e:
        CompactState.on_failure()
        logger.error(f"Error durante compactación: {e}")
        print(f"[Cortana-Compact] Error de compactación: {e}")
        return historial  # Retornar sin cambios si falla


def truncar_resultados_herramientas(historial: list, budget: int = 50000) -> list:
    """
    Tool Result Budget: cuando los resultados de herramientas exceden el budget,
    reemplaza los más viejos con un placeholder.
    Porteado de applyToolResultBudget de Claurst.
    """
    # Calcular tamaño total de resultados de herramientas
    total_chars = 0
    tool_indices = []  # (indice, tamaño)

    for i, msg in enumerate(historial):
        if isinstance(msg, dict) and msg.get("role") == "tool":
            content = msg.get("content", "")
            size = len(content) if isinstance(content, str) else len(str(content))
            total_chars += size
            tool_indices.append((i, size))

    if total_chars <= budget:
        return historial

    # Truncar desde los más viejos hasta estar bajo el budget
    exceso = total_chars - budget
    truncados = 0

    for idx, size in tool_indices:
        if exceso <= 0:
            break
        # Mantener la estructura completa del mensaje tool con tool_call_id
        if isinstance(historial[idx], dict):
            historial[idx]["content"] = "[resultado de herramienta truncado para ahorrar contexto]"
        exceso -= size
        truncados += 1

    if truncados > 0:
        logger.info(f"Tool Result Budget: {truncados} resultado(s) truncado(s)")
    
    return historial
