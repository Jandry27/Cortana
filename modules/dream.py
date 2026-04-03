# ============================================================
# CORTANA JARVIS - modules/dream.py
# Sistema de Consolidación de Memoria (Auto-Dream)
# ============================================================

import os
import logging
from config.settings import LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
from openai import OpenAI
from modules.state import CortanaState

logger = logging.getLogger("cortana.dream")
MEMORY_FILE = "MEMORY.md"

def cargar_memoria_persistente() -> str:
    """Retorna el contenido de la memoria a largo plazo."""
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
            return f.read()
    return "No hay memorias previas registradas."

def run_auto_dream():
    """
    Fase de Sueño: 
    Lee el historial de conversación actual localizado en memoria global (_historial),
    y lo comprime en datos a largo plazo sobrescribiendo MEMORY.md.
    """
    from modules.brain import _historial

    # Evitamos soñar si no ha pasado nada (menos de 3 mensajes además del system)
    if len(_historial) < 4:
        return
        
    print("\n[Cortana-Dream] Iniciando fase REM y consolidación de datos...")
    
    _cliente = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)
    
    memoria_vieja = cargar_memoria_persistente()
    
    # Extraemos un resumen de la charla actual
    chat_reciente = "\n".join([f"{m['role']}: {m['content']}" for m in _historial if m['role'] != 'system'])
    
    prompt = f"""Estarás realizando una consolidación de memoria (un 'sueño'). 
Tienes la Misión de mantener el archivo de memoria MEMORY.md de tu usuario por debajo de las 200 líneas.
Lee tu conversación reciente, identifica QUÉ le gusta al usuario, QUÉ han programado y extrae hechos útiles a largo plazo.
Luego combínalo con la vieja memoria.

[MEMORIA VIEJA]:
{memoria_vieja}

[CONVERSACIÓN DE HOY]:
{chat_reciente}

Escribe exclusivamente el nuevo contenido para el MEMORY.md en formato Markdown con viñetas. No hagas introducciones. Mantenlo técnico y estructurado.
"""

    try:
        respuesta = _cliente.chat.completions.create(
            model=LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        nueva_memoria = respuesta.choices[0].message.content.strip()
        
        with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
            f.write(nueva_memoria)
            
        print("[Cortana-Dream] Sueño finalizado. Memorias actualizadas a largo plazo en MEMORY.md.\n")
        logger.info("Auto-Dream ejecutado con éxito.")
    except Exception as e:
        logger.error(f"Error soñando: {e}")
        print(f"[Cortana-Dream] Fallo de encriptación sináptica: {e}")
