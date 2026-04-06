# ============================================================
# CORTANA JARVIS - modules/brain.py
# Módulo del Cerebro: LLM con personalidad de Cortana
# v2.1 — Integración con Open Claw + Claude Sonnet 4.6
# ============================================================

import logging
import json
from openai import OpenAI
from config.settings import (
    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, CORTANA_SYSTEM_PROMPT,
    MAX_TOOL_CYCLES, TOOL_RESULT_BUDGET, WORKING_DIRECTORY
)
from modules.state import CortanaState
from modules.agent import AGENT_TOOLS, HERRAMIENTAS_EJECUTABLES
from modules.dream import cargar_memoria_persistente
from modules.compact import necesita_compactar, compactar_historial, truncar_resultados_herramientas, estimar_tokens
from modules.context_analyzer import analizar_proyecto
from modules.openclaw_client import is_openclaw_available, get_openclaw_client

logger = logging.getLogger("cortana.brain")

# ---- INICIALIZACIÓN ----

# Cargar memorias a largo plazo
memoria_largo_plazo = cargar_memoria_persistente()

# Analizar contexto del proyecto al arranque
try:
    contexto_proyecto = analizar_proyecto(WORKING_DIRECTORY)
except Exception as e:
    contexto_proyecto = f"[No se pudo analizar el proyecto: {e}]"

# Construir system prompt final con memorias + contexto del proyecto
sys_prompt_final = (
    CORTANA_SYSTEM_PROMPT
    + "\n\n[MEMORIA A LARGO PLAZO DE SESIONES ANTERIORES]:\n" + memoria_largo_plazo
    + "\n\n[CONTEXTO DEL PROYECTO ACTUAL]:\n" + contexto_proyecto
)

# Historial de conversación (memoria de sesión)
_historial = [
    {"role": "system", "content": sys_prompt_final}
]

# Cliente LLM (funciona con LM Studio, Ollama, OpenAI, DeepSeek, etc.)
_cliente = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)

# Verificar si Open Claw está disponible
_openclaw_available = is_openclaw_available()
if _openclaw_available:
    logger.info("✅ Open Claw disponible - Usando Claude Sonnet 4.6 como backend")
    from modules.brain_openclaw import OpenClawBrain
    _openclaw_brain = OpenClawBrain(sys_prompt_final)
else:
    logger.warning("⚠️ Open Claw no disponible - Usando DeepSeek como fallback")
    _openclaw_brain = None


def pensar(texto_usuario: str, contexto_sistema: str = None) -> str:
    """
    Envía el texto al LLM y retorna la respuesta de Cortana.
    
    Usa Open Claw + Claude Sonnet 4.6 si está disponible, 
    de lo contrario usa DeepSeek como fallback.
    
    Args:
        texto_usuario: Lo que dijo el usuario
        contexto_sistema: Contexto adicional (ej: resultado de un comando)
    
    Returns:
        Respuesta de Cortana como string
    """
    # Usar Open Claw si está disponible
    if _openclaw_brain:
        return _openclaw_brain.pensar(texto_usuario, contexto_sistema)
    
    # Fallback a DeepSeek
    return _pensar_deepseek(texto_usuario, contexto_sistema)


def _pensar_deepseek(texto_usuario: str, contexto_sistema: str = None) -> str:
    """
    Función fallback usando DeepSeek (comportamiento original)
    """
    global _historial

    # Agregar contexto extra si existe
    mensaje_usuario = texto_usuario
    if contexto_sistema:
        mensaje_usuario = f"{texto_usuario}\n[Contexto del sistema: {contexto_sistema}]"

    _historial.append({"role": "user", "content": mensaje_usuario})

    CortanaState.is_thinking = True
    CortanaState.status_text = "Pensando..."
    CortanaState.tool_cycle = 0

    try:
        # ---- AUTO-COMPACT PRE-TURNO ----
        # Si el historial está muy lleno, compactarlo antes de enviar
        if necesita_compactar(_historial):
            print("[Cortana-Brain] ⚡ Contexto saturado — compactando...")
            CortanaState.status_text = "Compactando contexto..."
            _historial = compactar_historial(_historial)
            CortanaState.compact_count += 1

        # ---- TOOL RESULT BUDGET ----
        # Truncar resultados viejos de herramientas si exceden el budget
        _historial = truncar_resultados_herramientas(_historial, TOOL_RESULT_BUDGET)

        # Actualizar estimación de tokens
        CortanaState.estimated_tokens = estimar_tokens(_historial)

        # ---- BUCLE DE AGENTE AUTÓNOMO ----
        # El LLM puede invocar herramientas hasta MAX_TOOL_CYCLES veces
        for ciclo in range(MAX_TOOL_CYCLES):
            CortanaState.tool_cycle = ciclo

            # Inject system warning to force LLM to stop if close to limit
            if ciclo == MAX_TOOL_CYCLES - 5:
                logger.warning("Bucle cerca de agotarse, enviando advertencia al LLM para forzar respuesta.")
                advertencia = "\n\n[SISTEMA: ESTÁS CERCANO AL LÍMITE DE OPERACIONES POR ESTE TURNO. POR FAVOR GENERA UNA RESPUESTA FINAL AL USUARIO E INDICA LO QUE HAS COMPLETADO HASTA AHORA.]"
                
                # Para evitar romper la estructura de tool_calls (especialmente en Anthropic API), 
                # inyectamos la advertencia directamente en el último mensaje en lugar de crear uno de rol "system".
                ultimo_msg = _historial[-1]
                if isinstance(ultimo_msg, dict):
                    ultimo_msg["content"] = str(ultimo_msg.get("content", "")) + advertencia
                elif hasattr(ultimo_msg, "content"):
                    ultimo_msg.content = str(getattr(ultimo_msg, "content", "")) + advertencia

            respuesta_llm = _cliente.chat.completions.create(
                model=LLM_MODEL,
                messages=_historial,
                temperature=0.7,
                max_tokens=4096,
                tools=AGENT_TOOLS,
                tool_choice="auto",
            )

            mensaje = respuesta_llm.choices[0].message
            finish_reason = respuesta_llm.choices[0].finish_reason
            _historial.append(mensaje)

            # 1. ¿El LLM pidió invocar HERRAMIENTAS?
            if mensaje.tool_calls:
                CortanaState.status_text = "Ejecutando herramientas..."

                for tool_call in mensaje.tool_calls:
                    nombre = tool_call.function.name
                    try:
                        argumentos = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        argumentos = {}

                    CortanaState.current_tool = nombre
                    CortanaState.total_tools_used += 1
                    logger.debug(f"Ejecutando {nombre} con args={argumentos}")
                    print(f"  [{ciclo+1}/{MAX_TOOL_CYCLES}] 🔧 {nombre}")

                    # ---- EJECUTAR LA HERRAMIENTA ----
                    if nombre in HERRAMIENTAS_EJECUTABLES:
                        try:
                            resultado_accion = HERRAMIENTAS_EJECUTABLES[nombre](**argumentos)
                        except TypeError as e:
                            resultado_accion = f"[ERROR] Argumentos inválidos para {nombre}: {e}"
                        except Exception as e:
                            resultado_accion = f"[ERROR] Fallo en {nombre}: {e}"
                    else:
                        resultado_accion = f"[ERROR] Herramienta '{nombre}' no reconocida."

                    # Devolver resultado al LLM
                    mensaje_tool_result = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(resultado_accion)
                    }
                    _historial.append(mensaje_tool_result)

                CortanaState.current_tool = ""
                CortanaState.status_text = "Pensando..."

                # ---- AUTO-COMPACT MID-LOOP ----
                # Verificar si necesitamos compactar durante el bucle
                if necesita_compactar(_historial):
                    print("[Cortana-Brain] ⚡ Compactación mid-loop...")
                    _historial = compactar_historial(_historial)
                    CortanaState.compact_count += 1

                continue  # Volver al bucle para que el LLM procese los resultados

            # 2. ¿Se cortó por max_tokens? → Recovery automático
            if finish_reason == "length":
                logger.info("Respuesta cortada por max_tokens — solicitando continuación")
                _historial.append({
                    "role": "user",
                    "content": "[SISTEMA] Tu respuesta fue cortada. Continúa exactamente donde te quedaste."
                })
                continue

            # 3. Si NO pidió herramientas ni fue cortado → Respuesta final
            texto_final = (mensaje.content or "").strip()

            # Gestión del historial: confiamos en Auto-Compact pre y mid loop para longitud, 
            # no cortamos arbitrariamente para evitar separar llamadas a herramientas.

            logger.debug(f"Respuesta Final de Cortana: {texto_final[:100]}...")
            CortanaState.is_thinking = False
            CortanaState.status_text = "Lista"
            CortanaState.tool_cycle = 0
            CortanaState.current_tool = ""
            return texto_final

        # Si agotamos los ciclos sin respuesta final
        CortanaState.is_thinking = False
        CortanaState.status_text = "Lista"
        return "He completado el análisis con las herramientas disponibles. ¿Necesitas algo más específico o quieres que continúe con otra tarea?"

    except Exception as e:
        logger.error(f"Error en LLM/Bucle Agente: {e}")
        CortanaState.is_thinking = False
        CortanaState.status_text = "Error"
        CortanaState.current_tool = ""
        return f"Error en los sistemas, Jefe. Anomalía detectada: {e}"


def limpiar_historial():
    """Reinicia el historial de conversación, pero retiene la memoria base."""
    global _historial
    memoria_largo_plazo = cargar_memoria_persistente()
    
    try:
        contexto_proyecto = analizar_proyecto(WORKING_DIRECTORY)
    except Exception:
        contexto_proyecto = ""

    sys_prompt_final = (
        CORTANA_SYSTEM_PROMPT
        + "\n\n[MEMORIA A LARGO PLAZO DE SESIONES ANTERIORES]:\n" + memoria_largo_plazo
        + "\n\n[CONTEXTO DEL PROYECTO ACTUAL]:\n" + contexto_proyecto
    )
    
    # Limpiar historial de DeepSeek
    _historial = [{"role": "system", "content": sys_prompt_final}]
    
    # Limpiar historial de Open Claw si está disponible
    if _openclaw_brain:
        _openclaw_brain.limpiar_historial(sys_prompt_final)
    
    CortanaState.compact_count = 0
    CortanaState.tool_cycle = 0
    CortanaState.estimated_tokens = 0
    logger.info("Historial limpiado (Memoria persistente y contexto de proyecto intactos).")
