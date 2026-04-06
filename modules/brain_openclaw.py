# ============================================================
# CORTANA JARVIS - modules/brain_openclaw.py
# Integración avanzada con Open Claw + Claude Sonnet 4.6
# ============================================================

import logging
import json
from typing import List, Dict, Any, Optional
from modules.openclaw_client import get_openclaw_client
from modules.compact import necesita_compactar, compactar_historial, truncar_resultados_herramientas, estimar_tokens
from modules.state import CortanaState
from modules.agent import AGENT_TOOLS, HERRAMIENTAS_EJECUTABLES
from config.settings import MAX_TOOL_CYCLES, TOOL_RESULT_BUDGET

logger = logging.getLogger("cortana.brain.openclaw")

class OpenClawBrain:
    """Cerebro de Cortana usando Open Claw + Claude Sonnet 4.6"""
    
    def __init__(self, system_prompt: str):
        # Inyectar herramientas disponibles y formato requerido
        tools_desc = "\n\n[HERRAMIENTAS DISPONIBLES]\nTienes las siguientes herramientas:\n"
        for tool in AGENT_TOOLS:
            tools_desc += f"- {tool['function']['name']}: {tool['function']['description']}\n"
            
        tools_instructions = "\n\n[INSTRUCCIONES DE HERRAMIENTAS]\nPara usar una herramienta, DEBES usar EXACTAMENTE este formato en tu respuesta:\n[TOOL_CALL: nombre_herramienta, args: {\"arg1\": \"valor1\"}]\nEjemplo: [TOOL_CALL: ejecutar_shell, args: {\"comando\": \"ls -la\"}]\nNo inventes herramientas, solo usa las permitidas."
        
        self.system_prompt = system_prompt + tools_desc + tools_instructions
        self.client = get_openclaw_client()
        self.historial = [{"role": "system", "content": self.system_prompt}]
        
    def _call_openclaw_api(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        """Llamar a la API de Open Claw"""
        try:
            result = self.client.chat_completion(
                messages=messages,
                model="claude-3-5-sonnet-20241022",
                temperature=0.7,
                max_tokens=4096
            )
            
            if "error" in result:
                logger.error(f"Error en Open Claw API: {result['error']}")
                return {"error": result["error"]}
                
            return result
            
        except Exception as e:
            logger.error(f"Excepción en Open Claw API: {e}")
            return {"error": str(e)}
    
    def _extract_tool_calls(self, message: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extraer llamadas a herramientas del mensaje de Claude"""
        content = message.get("content", "")
        
        # Claude no usa el mismo formato que OpenAI para tool calls
        # Necesitamos parsear el contenido para encontrar llamadas a herramientas
        tool_calls = []
        
        # Buscar patrones de llamadas a herramientas en el texto
        # Ejemplo: [TOOL_CALL: ejecutar_shell, args: {"comando": "ls"}]
        import re
        
        tool_pattern = r'\[TOOL_CALL:\s*(\w+),\s*args:\s*({.*?})\]'
        matches = re.findall(tool_pattern, content, re.DOTALL)
        
        for tool_name, args_str in matches:
            try:
                args = json.loads(args_str)
                tool_calls.append({
                    "function": {
                        "name": tool_name,
                        "arguments": args_str
                    }
                })
            except json.JSONDecodeError:
                logger.warning(f"No se pudo parsear args para {tool_name}: {args_str}")
                
        return tool_calls
    
    def _remove_tool_calls_from_content(self, content: str) -> str:
        """Remover las llamadas a herramientas del contenido para mostrar al usuario"""
        import re
        tool_pattern = r'\[TOOL_CALL:\s*\w+,\s*args:\s*{.*?}\](?:\n|$)'
        return re.sub(tool_pattern, '', content).strip()
    
    def pensar(self, texto_usuario: str, contexto_sistema: str = None) -> str:
        """
        Procesar pensamiento usando Open Claw + Claude Sonnet 4.6
        
        Args:
            texto_usuario: Lo que dijo el usuario
            contexto_sistema: Contexto adicional del sistema
            
        Returns:
            Respuesta de Cortana
        """
        # Agregar contexto extra si existe
        mensaje_usuario = texto_usuario
        if contexto_sistema:
            mensaje_usuario = f"{texto_usuario}\n[Contexto del sistema: {contexto_sistema}]"
        
        self.historial.append({"role": "user", "content": mensaje_usuario})
        
        CortanaState.is_thinking = True
        CortanaState.status_text = "Pensando con Claude..."
        CortanaState.tool_cycle = 0
        
        try:
            # ---- AUTO-COMPACT PRE-TURNO ----
            if necesita_compactar(self.historial):
                print("[Cortana-Brain] ⚡ Contexto saturado — compactando...")
                CortanaState.status_text = "Compactando contexto..."
                self.historial = compactar_historial(self.historial)
                CortanaState.compact_count += 1
            
            # ---- TOOL RESULT BUDGET ----
            self.historial = truncar_resultados_herramientas(self.historial, TOOL_RESULT_BUDGET)
            
            # Actualizar estimación de tokens
            CortanaState.estimated_tokens = estimar_tokens(self.historial)
            
            # ---- BUCLE DE AGENTE AUTÓNOMO ----
            for ciclo in range(MAX_TOOL_CYCLES):
                CortanaState.tool_cycle = ciclo
                
                # Advertencia cerca del límite
                if ciclo == MAX_TOOL_CYCLES - 5:
                    logger.warning("Bucle cerca de agotarse, enviando advertencia al LLM")
                    advertencia = "\n\n[SISTEMA: ESTÁS CERCANO AL LÍMITE DE OPERACIONES POR ESTE TURNO. POR FAVOR GENERA UNA RESPUESTA FINAL AL USUARIO E INDICA LO QUE HAS COMPLETADO HASTA AHORA.]"
                    
                    ultimo_msg = self.historial[-1]
                    if isinstance(ultimo_msg, dict):
                        ultimo_msg["content"] = str(ultimo_msg.get("content", "")) + advertencia
                    elif hasattr(ultimo_msg, "content"):
                        ultimo_msg.content = str(getattr(ultimo_msg, "content", "")) + advertencia
                
                # Llamar a Open Claw
                result = self._call_openclaw_api(self.historial)
                
                if "error" in result:
                    CortanaState.is_thinking = False
                    CortanaState.status_text = "Error"
                    return f"Error con Open Claw: {result['error']}"
                
                try:
                    message = result["choices"][0]["message"]
                    content = message.get("content", "")
                    
                    # Extraer llamadas a herramientas
                    tool_calls = self._extract_tool_calls(message)
                    
                    # Guardar mensaje en historial
                    self.historial.append({"role": "assistant", "content": content})
                    
                    # 1. ¿Hay llamadas a herramientas?
                    if tool_calls:
                        CortanaState.status_text = "Ejecutando herramientas..."
                        
                        for tool_call in tool_calls:
                            tool_name = tool_call["function"]["name"]
                            args_str = tool_call["function"]["arguments"]
                            
                            try:
                                argumentos = json.loads(args_str)
                            except json.JSONDecodeError:
                                argumentos = {}
                            
                            CortanaState.current_tool = tool_name
                            CortanaState.total_tools_used += 1
                            logger.debug(f"Ejecutando {tool_name} con args={argumentos}")
                            print(f"  [{ciclo+1}/{MAX_TOOL_CYCLES}] 🔧 {tool_name}")
                            
                            # Ejecutar la herramienta
                            if tool_name in HERRAMIENTAS_EJECUTABLES:
                                try:
                                    resultado_accion = HERRAMIENTAS_EJECUTABLES[tool_name](**argumentos)
                                except TypeError as e:
                                    resultado_accion = f"[ERROR] Argumentos inválidos para {tool_name}: {e}"
                                except Exception as e:
                                    resultado_accion = f"[ERROR] Fallo en {tool_name}: {e}"
                            else:
                                resultado_accion = f"[ERROR] Herramienta '{tool_name}' no reconocida."
                            
                            # Agregar resultado al historial
                            self.historial.append({
                                "role": "user",
                                "content": f"[Resultado de {tool_name}]: {resultado_accion}"
                            })
                        
                        CortanaState.current_tool = ""
                        CortanaState.status_text = "Pensando..."
                        
                        # Auto-compact mid-loop
                        if necesita_compactar(self.historial):
                            print("[Cortana-Brain] ⚡ Compactación mid-loop...")
                            self.historial = compactar_historial(self.historial)
                            CortanaState.compact_count += 1
                        
                        continue  # Volver al bucle
                    
                    # 2. Si no hay herramientas → Respuesta final
                    texto_final = self._remove_tool_calls_from_content(content)
                    
                    CortanaState.is_thinking = False
                    CortanaState.status_text = "Lista"
                    CortanaState.tool_cycle = 0
                    CortanaState.current_tool = ""
                    
                    return texto_final.strip()
                    
                except (KeyError, IndexError) as e:
                    logger.error(f"Error parseando respuesta de Open Claw: {e} - {result}")
                    CortanaState.is_thinking = False
                    CortanaState.status_text = "Error"
                    return f"Error parseando respuesta de Open Claw: {result}"
            
            # Si agotamos los ciclos
            CortanaState.is_thinking = False
            CortanaState.status_text = "Lista"
            return "He completado el análisis con las herramientas disponibles. ¿Necesitas algo más específico?"
            
        except Exception as e:
            logger.error(f"Error en OpenClawBrain: {e}")
            CortanaState.is_thinking = False
            CortanaState.status_text = "Error"
            return f"Error en los sistemas con Open Claw, Jefe: {e}"
    
    def limpiar_historial(self, system_prompt: str):
        """Reiniciar el historial"""
        self.historial = [{"role": "system", "content": system_prompt}]
        CortanaState.compact_count = 0
        CortanaState.tool_cycle = 0
        CortanaState.estimated_tokens = 0