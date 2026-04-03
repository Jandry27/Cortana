# ============================================================
# CORTANA JARVIS - modules/state.py
# Módulo de Estado Compartido para la Interfaz Gráfica
# ============================================================

class CortanaState:
    """
    Clase estática para compartir el estado de la IA entre múltiples hilos (Threads).
    La Interfaz Gráfica lee estos valores a 60 FPS sin interrumpir el proceso de fondo.
    """
    status_text = "Esperando..."   # Texto que aparece abajo (ej. "Escuchando...")
    is_speaking = False            # True cuando está reproduciendo audio
    is_thinking = False            # True cuando llama al LLM
    is_listening = False           # True cuando detectó el wake word y está capturando audio
