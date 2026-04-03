# ============================================================
# CORTANA JARVIS - modules/brain.py
# Módulo del Cerebro: LLM con personalidad de Cortana
# ============================================================

import logging
import json
from openai import OpenAI
from config.settings import (
    LLM_BASE_URL, LLM_API_KEY, LLM_MODEL, CORTANA_SYSTEM_PROMPT
)
from modules.state import CortanaState
from modules.agent import AGENT_TOOLS, HERRAMIENTAS_EJECUTABLES
from modules.dream import cargar_memoria_persistente

logger = logging.getLogger("cortana.brain")

# Historial de conversación (memoria de sesión con recuerdos de largo plazo incrustados)
memoria_largo_plazo = cargar_memoria_persistente()
sys_prompt_final = CORTANA_SYSTEM_PROMPT + "\n\n[MEMORIA A LARGO PLAZO DE SESIONES ANTERIORES]:\n" + memoria_largo_plazo

_historial = [
    {"role": "system", "content": sys_prompt_final}
]

# Cliente LLM (funciona con LM Studio, Ollama, OpenAI, etc.)
_cliente = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)


def pensar(texto_usuario: str, contexto_sistema: str = None) -> str:
    """
    Envía el texto al LLM y retorna la respuesta de Cortana.
    
    Args:
        texto_usuario: Lo que dijo el usuario
        contexto_sistema: Contexto adicional (ej: resultado de un comando)
    
    Returns:
        Respuesta de Cortana como string
    """
    global _historial

    # Agregar contexto extra si existe (resultado de acciones del sistema)
    mensaje_usuario = texto_usuario
    if contexto_sistema:
        mensaje_usuario = f"{texto_usuario}\n[Contexto del sistema: {contexto_sistema}]"

    _historial.append({"role": "user", "content": mensaje_usuario})

    CortanaState.is_thinking = True
    CortanaState.status_text = "Pensando..."

    try:
        # ---- BUCLE DE AGENTE AUTÓNOMO ----
        # El LLM puede pedir invocar herramientas varias veces antes de contestarle al usuario.
        for _ in range(5):  # Máximo 5 saltos automatizados de herramientas
            respuesta_llm = _cliente.chat.completions.create(
                model=LLM_MODEL,
                messages=_historial,
                temperature=0.7,
                max_tokens=2000,
                tools=AGENT_TOOLS,           # Le enseñamos las herramientas
                tool_choice="auto",          # El LLM decide si las usa o no
            )
            
            # Obtener los datos del mensaje
            mensaje = respuesta_llm.choices[0].message
            _historial.append(mensaje) # Lo guardamos en el historial del LLM
            
            # 1. ¿El LLM pidió invocar HERRAMIENTAS en este turno?
            if mensaje.tool_calls:
                CortanaState.status_text = "Modificando..."
                # Iterar sobre las solicitudes simultáneas que envió el LLM
                for tool_call in mensaje.tool_calls:
                    nombre_herramienta = tool_call.function.name
                    argumentos = json.loads(tool_call.function.arguments)
                    
                    logger.debug(f"Ejecutando {nombre_herramienta} con args={argumentos}")
                    
                    # ---- MODO NÚCLEO ----
                    # Aquí la IA ejecuta la acción física ABSOLUTA usando los scripts definidos
                    resultado_accion = HERRAMIENTAS_EJECUTABLES[nombre_herramienta](**argumentos)
                    
                    # Le devolvemos el resultado al LLM inyectándolo en su cerebro y continuamos el bucle
                    mensaje_tool_result = {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": nombre_herramienta,
                        "content": str(resultado_accion)
                    }
                    _historial.append(mensaje_tool_result)
                # Volvemos al `for _ in range(5)` para que la IA lea lo que devolvió la consola.
                continue

            # 2. Si NO pide herramientas, significa que terminó y ya tiene la respuesta final
            texto_final = mensaje.content.strip()
            
            # Limitar historial a 20 mensajes para no sobrecargar el contexto
            if len(_historial) > 21:  
                _historial = [_historial[0]] + _historial[-20:]

            logger.debug(f"Respuesta Final de Cortana: {texto_final}")
            CortanaState.is_thinking = False
            return texto_final

    except Exception as e:
        logger.error(f"Error en LLM/Bucle Agente: {e}")
        CortanaState.is_thinking = False
        return f"Error en la invocación de herramientas, Jefe. Los sistemas devolvieron esta anomalía: {e}"


def limpiar_historial():
    """Reinicia el historial de conversación, pero retiene la memoria base."""
    global _historial
    memoria_largo_plazo = cargar_memoria_persistente()
    sys_prompt_final = CORTANA_SYSTEM_PROMPT + "\n\n[MEMORIA A LARGO PLAZO DE SESIONES ANTERIORES]:\n" + memoria_largo_plazo
    _historial = [{"role": "system", "content": sys_prompt_final}]
    logger.info("Historial de conversación limpiado (Memoria persistente intacta).")
