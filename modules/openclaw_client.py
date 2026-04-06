# ============================================================
# CORTANA JARVIS - modules/openclaw_client.py
# Cliente para integrar Open Claw con Claude API
# ============================================================

import requests
import json
import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger("cortana.openclaw")

class OpenClawClient:
    """Cliente para comunicarse con Open Claw Gateway"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:18789"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": "Bearer 5d07d6991c9cead8a5e9508010333147d967db3aa32eeb60"
        })
        
    def health_check(self) -> bool:
        """Verificar si Open Claw está funcionando"""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200 and response.json().get("ok", False)
        except Exception as e:
            logger.error(f"Error en health check: {e}")
            return False
    
    def get_agent_info(self) -> Dict[str, Any]:
        """Obtener información del agente configurado"""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/agent/info", timeout=5)
            if response.status_code == 200:
                return response.json()
            return {}
        except Exception as e:
            logger.error(f"Error obteniendo info del agente: {e}")
            return {}
    
    def chat_completion(self, messages: List[Dict[str, str]], 
                       model: str = "claude-3-5-sonnet-20241022",
                       temperature: float = 0.7,
                       max_tokens: int = 4096) -> Dict[str, Any]:
        """
        Enviar mensajes a Open Claw para obtener respuesta de Claude
        
        Args:
            messages: Lista de mensajes en formato OpenAI
            model: Modelo a usar (default: Claude Sonnet 4.6)
            temperature: Creatividad (0.0-1.0)
            max_tokens: Máximo de tokens en respuesta
            
        Returns:
            Respuesta de la API
        """
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False
        }
        
        try:
            response = self.session.post(
                f"{self.base_url}/api/v1/chat/completions",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Error en API: {response.status_code} - {response.text}")
                return {"error": f"API error {response.status_code}", "details": response.text}
                
        except Exception as e:
            logger.error(f"Error en chat completion: {e}")
            return {"error": str(e)}
    
    def simple_chat(self, prompt: str, system_prompt: str = None) -> str:
        """
        Conversación simple con Claude a través de Open Claw
        
        Args:
            prompt: Prompt del usuario
            system_prompt: Prompt del sistema (opcional)
            
        Returns:
            Respuesta de Claude como string
        """
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        result = self.chat_completion(messages)
        
        if "error" in result:
            return f"Error con Open Claw: {result['error']}"
        
        try:
            return result["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as e:
            logger.error(f"Error parseando respuesta: {e} - {result}")
            return f"Error parseando respuesta de Open Claw: {result}"


# Instancia global del cliente
_openclaw_client = OpenClawClient()

def get_openclaw_client() -> OpenClawClient:
    """Obtener la instancia global del cliente Open Claw"""
    return _openclaw_client

def is_openclaw_available() -> bool:
    """Verificar si Open Claw está disponible"""
    return _openclaw_client.health_check()

def chat_with_claude(prompt: str, system_prompt: str = None) -> str:
    """
    Función de conveniencia para chatear con Claude
    
    Args:
        prompt: Prompt del usuario
        system_prompt: Prompt del sistema (opcional)
        
    Returns:
        Respuesta de Claude
    """
    return _openclaw_client.simple_chat(prompt, system_prompt)