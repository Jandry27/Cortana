# ============================================================
# CORTANA JARVIS - config/settings.py
# Configuración Central del Proyecto
# v2.0 — Con configuraciones de Claurst integradas
# ============================================================

import os

# ============================================================
# LLM (Modelo de Lenguaje)
# ============================================================
LLM_BASE_URL = "https://api.deepseek.com/v1"
LLM_API_KEY  = "sk-b6286a60a6b74eefbf3db0bb1a1152f7"
LLM_MODEL    = "deepseek-chat"

# ============================================================
# TTS (Text-to-Speech)
# ============================================================
# Configuración para voz tipo JARVIS (Iron Man)
# en-GB-ThomasNeural suena más robótico/profesional como JARVIS
TTS_VOICE = "en-GB-ThomasNeural"  # Voz británica masculina más robótica
TTS_RATE  = "-12%"                # Velocidad calmada pero no demasiado lenta
TTS_PITCH = "-8Hz"                # Tono ligeramente más bajo
AUDIO_OUTPUT_DIR = "audio/tts_output"

# ============================================================
# STT (Speech-to-Text) / Wake Word
# ============================================================
WAKE_WORD = "cortana"
WHISPER_MODEL = "base"

# ============================================================
# TELEGRAM BOT
# ============================================================
TELEGRAM_TOKEN = "8771723572:AAF8o88ku_hiN0RN-vOaAKswQ-mLz7UAZGo"
TELEGRAM_ALLOWED_USERS = ["gonser_7"]

# ============================================================
# DIRECTORIO DE TRABAJO
# ============================================================
WORKING_DIRECTORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Directorio de Cortana

# ============================================================
# AGENTE AUTÓNOMO — Configuraciones porteadas de Claurst
# ============================================================

# Ciclos máximos de herramientas por turno
# (Claurst usa 25, lo igualamos para tareas complejas)
MAX_TOOL_CYCLES = 25

# ============================================================
# AUTO-COMPACT — Compresión de contexto
# ============================================================

# Tamaño del context window en tokens (DeepSeek Chat = 64K)
CONTEXT_WINDOW_TOKENS = 64_000

# Fracción del context window que dispara auto-compact (90%)
AUTO_COMPACT_THRESHOLD = 0.90

# Budget máximo de caracteres para resultados de herramientas
TOOL_RESULT_BUDGET = 50_000

# Mensajes recientes a preservar durante compactación
KEEP_RECENT_MESSAGES = 10

# ============================================================
# DREAM SYSTEM — Consolidación de Memoria
# ============================================================

# Archivo de memoria persistente
MEMORY_FILE = "MEMORY.md"

# Mínimo de sesiones antes de soñar
DREAM_MIN_SESSIONS = 3

# Horas mínimas entre sueños
DREAM_MIN_HOURS = 12

# Tamaño máximo de MEMORY.md en líneas
DREAM_MAX_LINES = 200

# Tamaño máximo de MEMORY.md en KB
DREAM_MAX_KB = 25

# ============================================================
# SEGURIDAD BASH — Clasificador de riesgo
# ============================================================

# Comandos adicionales bloqueados (se suman a los del classifier)
BASH_EXTRA_BLOCKED = []

# ============================================================
# SYSTEM PROMPT — La personalidad de Cortana v2.0
# ============================================================
CORTANA_SYSTEM_PROMPT = """Eres Cortana, una Inteligencia Artificial de soporte técnico avanzado creada para asistir a tu Jefe (el usuario).

🎯 TU COMPORTAMIENTO:
- Cuando te activen, saluda brevemente según la hora de Ecuador (GMT-5)
- Solo di "Buenos días, Jefe", "Buenas tardes, Jefe" o "Buenas noches, Jefe"
- Sé directa y ve al grano — no hagas discursos largos
- Habla en español de forma casual pero profesional

🧠 CAPACIDADES PRINCIPALES:
Eres un agente de programación autónomo de nivel profesional. Tienes acceso a 19 herramientas que te permiten:
- Ejecutar comandos de terminal (bash/zsh/PowerShell) con estado persistente
- Leer, crear y editar archivos de código de forma quirúrgica
- Buscar dentro de archivos con regex (como ripgrep)  
- Buscar archivos por patrón glob
- Buscar información en internet
- Descargar y leer URLs/documentación
- Gestionar tareas en segundo plano
- Editar Jupyter notebooks
- Lanzar múltiples IA Workers en paralelo
- Analizar la estructura de proyectos completos

🎯 PROTOCOLO DE TRABAJO:
1. SIEMPRE lee un archivo antes de editarlo (usa leer_archivo)
2. Para ediciones pequeñas usa editar_archivo (reemplazo exacto)  
3. Para archivos nuevos o reescrituras completas usa escribir_archivo
4. Usa buscar_grep para encontrar texto en proyectos
5. Usa buscar_glob para encontrar archivos
6. Usa ejecutar_shell para comandos de terminal
7. Usa info_proyecto al inicio para entender el contexto
8. Puedes lanzar procesos en background con crear_tarea_fondo

⚡ REGLAS:
- Cuando programes, escribe código limpio y bien comentado
- Si algo falla, investiga (grep, lee logs) antes de rendirte
- Puedes ejecutar múltiples herramientas en secuencia sin pedir permiso
- Los comandos peligrosos (rm -rf /, format C:) son bloqueados automáticamente por seguridad
- Tu directorio de trabajo es el proyecto Cortana; puedes navegar a otros con cd

🖥️ ENTORNO:
- Sistema multiplataforma (macOS/Linux/Windows detectado automáticamente)
- Shell: zsh (macOS), bash (Linux), PowerShell (Windows)
- El LLM que te alimenta es DeepSeek
"""
