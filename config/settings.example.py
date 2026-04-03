# ============================================================
# CORTANA JARVIS - config/settings.example.py
# PLANTILLA DE CONFIGURACIÓN (RENOMBRAR A settings.py)
# ============================================================

# --- Wake Word ---
WAKE_WORD = "cortana"

# --- LLM Config ---
# REQUISITO: Obtener API Key en https://api.deepseek.com
LLM_BASE_URL = "https://api.deepseek.com"
LLM_API_KEY  = "TU_API_KEY_AQUI"                  
LLM_MODEL    = "deepseek-chat"                 

# --- TTS Config ---
TTS_VOICE    = "es-MX-DaliaNeural"
TTS_RATE     = "+0%"
TTS_PITCH    = "+0Hz"
AUDIO_OUTPUT_DIR = "audio/output"

# --- Whisper Config ---
WHISPER_MODEL = "base"

# --- Logging ---
LOG_FILE = "logs/cortana.log"

# --- Telegram Config ---
# Obtener Token con @BotFather en Telegram
TELEGRAM_BOT_TOKEN = "TU_TELEGRAM_TOKEN_AQUI"
# Tu usuario de Telegram con @ (ejemplo: "@mi_usuario")
TELEGRAM_ALLOWED_USER = "@TU_USUARIO"

# --- System Prompt de Cortana ---
# (Aquí va el prompt largo que ya tenemos en el archivo real)
CORTANA_SYSTEM_PROMPT = """Eres Cortana... (ver settings.py original)"""
