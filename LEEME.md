# CORTANA JARVIS - Guía de Instalación

## Estructura del Proyecto

```
Cortana/
├── main.py                  ← Punto de entrada principal
├── test_modulos.py          ← Prueba módulos individualmente
├── requirements.txt         ← Dependencias Python
├── LEEME.md                 ← Esta guía
│
├── config/
│   ├── __init__.py
│   └── settings.py          ← Toda la configuración aquí
│
├── modules/
│   ├── __init__.py
│   ├── listener.py          ← Los Oídos (STT + Wake Word)
│   ├── brain.py             ← El Cerebro (LLM)
│   ├── hands.py             ← Las Manos (Control del sistema)
│   └── voice.py             ← La Voz (TTS + hook RVC)
│
├── audio/
│   ├── output/              ← Audios generados (temporales)
│   └── rvc_models/          ← Aquí va tu modelo RVC (.pth)
│
└── logs/
    └── cortana.log          ← Log de errores
```

## Instalación Paso a Paso

### 1. Requisitos previos
- Python 3.10 o superior
- pip actualizado: `python -m pip install --upgrade pip`

### 2. Instalar dependencias

```bash
cd C:\Users\PC\Desktop\Cortana
pip install -r requirements.txt
```

> ⚠️ Si `pyaudio` falla, instálalo con:
> `pip install pipwin && pipwin install pyaudio`

### 3. Configurar el LLM (Cerebro)

**Opción A - LM Studio (recomendado, gratis y local):**
1. Descarga LM Studio desde: https://lmstudio.ai
2. Descarga un modelo (ej: Llama 3.1 8B, Mistral 7B, o Phi-3)
3. Inicia el servidor local en LM Studio (puerto 1234)
4. La configuración ya apunta a `http://localhost:1234/v1`

**Opción B - Ollama (también gratis y local):**
```bash
ollama serve
ollama pull llama3
```
Cambia en `config/settings.py`:
```python
LLM_BASE_URL = "http://localhost:11434/v1"
LLM_MODEL    = "llama3"
```

**Opción C - OpenAI (de pago):**
Cambia en `config/settings.py`:
```python
LLM_BASE_URL = "https://api.openai.com/v1"
LLM_API_KEY  = "sk-TU_API_KEY_AQUI"
LLM_MODEL    = "gpt-4o-mini"
```

### 4. Probar módulos individualmente

```bash
# Probar que la voz funcione
python test_modulos.py voz

# Probar el control del sistema
python test_modulos.py manos

# Probar el micrófono
python test_modulos.py mic

# Probar el cerebro (requiere LLM activo)
python test_modulos.py cerebro
```

### 5. Ejecutar Cortana

```bash
# Modo voz (principal)
python main.py

# Modo texto (sin micrófono, para pruebas)
python main.py --texto
```

## Comandos de Voz Disponibles

| Lo que dices | Lo que hace |
|---|---|
| "abre Chrome / Firefox / Edge" | Abre el navegador |
| "abre descargas / documentos / escritorio" | Abre la carpeta |
| "abre notepad / calculadora / paint" | Abre la app |
| "busca [término]" | Busca en Google |
| "uso de CPU / RAM / espacio en disco" | Info del sistema |
| "apaga el equipo" | Apaga en 10s |
| "reinicia el equipo" | Reinicia en 10s |
| "olvida todo" | Limpia el historial |

## Fase 2: Integración RVC (Clonación de Voz)

Cuando quieras la voz exacta de Cortana:
1. Consigue/entrena un modelo RVC de la actriz de doblaje
2. Coloca el archivo `.pth` en `audio/rvc_models/`
3. Descomenta el hook en `modules/voice.py`

## Personalización

Edita `config/settings.py` para cambiar:
- `WAKE_WORD` → La palabra que activa a Cortana
- `TTS_VOICE` → La voz de edge-tts
- `WHISPER_MODEL` → Precisión del reconocimiento de voz
- `CORTANA_SYSTEM_PROMPT` → La personalidad de la IA
