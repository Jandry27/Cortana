# ============================================================
# CORTANA JARVIS - modules/state.py
# Módulo de Estado Compartido para la Interfaz Gráfica
# v2.0 — Con estados de los subsistemas de Claurst
# ============================================================

import time


class CortanaState:
    """
    Clase estática para compartir el estado de la IA entre múltiples hilos (Threads).
    La Interfaz Gráfica lee estos valores a 60 FPS sin interrumpir el proceso de fondo.
    
    v2.0: Añadidos estados de shell, compact, dream y background tasks
    """
    
    # ---- Estados originales ----
    status_text = "Esperando..."   # Texto que aparece abajo (ej. "Escuchando...")
    is_speaking = False            # True cuando está reproduciendo audio
    is_thinking = False            # True cuando llama al LLM
    is_listening = False           # True cuando detectó el wake word y está capturando audio

    # ---- Estados del Agente (nuevos de Claurst) ----
    current_tool = ""              # Herramienta en ejecución ahora
    tool_cycle = 0                 # Ciclo actual del bucle de herramientas (0-25)
    total_tools_used = 0           # Total de herramientas usadas en la sesión

    # ---- Estados de Auto-Compact ----
    compact_count = 0              # Compactaciones totales en la sesión
    estimated_tokens = 0           # Estimación de tokens actuales en el historial

    # ---- Estados del Dream System ----
    session_count = 0              # Sesiones desde el último sueño
    last_dream_time = 0.0          # Timestamp del último sueño (epoch)
    is_dreaming = False            # True cuando está consolidando memoria

    # ---- Estados del Shell ----
    shell_cwd = ""                 # Directorio de trabajo actual del shell

    # ---- Background Tasks ----
    active_tasks = 0               # Tareas en background actualmente corriendo
