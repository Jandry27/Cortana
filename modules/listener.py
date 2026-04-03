# ============================================================
# CORTANA JARVIS - modules/listener.py
# Módulo de Escucha: Wake Word + Captura de Audio + STT Whisper
# ============================================================

import speech_recognition as sr
import whisper
import sounddevice as sd
import scipy.io.wavfile as wav
import numpy as np
import tempfile
import os
import logging
from colorama import Fore, Style

from config.settings import WAKE_WORD, WHISPER_MODEL
from modules.state import CortanaState

logger = logging.getLogger("cortana.listener")

# ---- Carga del modelo Whisper (se hace una sola vez al inicio) ----
print(f"{Fore.CYAN}[Cortana] Cargando modelo Whisper '{WHISPER_MODEL}'...{Style.RESET_ALL}")
_whisper_model = whisper.load_model(WHISPER_MODEL)
print(f"{Fore.GREEN}[Cortana] Modelo Whisper listo.{Style.RESET_ALL}")


def _grabar_audio(duracion_seg: int = 5, sample_rate: int = 16000) -> str:
    """
    Graba audio del micrófono por `duracion_seg` segundos.
    Retorna la ruta al archivo .wav temporal.
    """
    print(f"{Fore.YELLOW}[Cortana] Escuchando por {duracion_seg} segundos...{Style.RESET_ALL}")
    audio = sd.rec(
        int(duracion_seg * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16"
    )
    sd.wait()  # Espera hasta que termine la grabación

    # Guardar en archivo temporal
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wav.write(tmp.name, sample_rate, audio)
    return tmp.name


def _transcribir(ruta_audio: str) -> str:
    """
    Usa Whisper para transcribir el audio a texto.
    """
    CortanaState.status_text = "Analizando voz..."
    resultado = _whisper_model.transcribe(ruta_audio, language="es", fp16=False)
    os.unlink(ruta_audio)  # Borrar archivo temporal
    texto = resultado["text"].strip().lower()
    logger.debug(f"Transcripción: {texto}")
    return texto


def escuchar_wake_word() -> bool:
    """
    Escucha continuamente en fragmentos cortos buscando el wake word.
    Retorna True cuando detecta la palabra de activación.
    """
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    recognizer.dynamic_energy_threshold = True

    with sr.Microphone(sample_rate=16000) as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)
        print(f"{Fore.BLUE}[Cortana] En espera... (Di '{WAKE_WORD.upper()}' para activarme){Style.RESET_ALL}")
        
        # Resetear estado gráfico
        CortanaState.is_listening = False
        CortanaState.is_thinking = False
        CortanaState.is_speaking = False
        CortanaState.status_text = "En espera..."

        while True:
            try:
                # Escucha hasta que haya silencio (frase corta)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=3)

                # Guardar en temporal y transcribir con Whisper
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    f.write(audio.get_wav_data())
                    ruta = f.name

                texto = _transcribir(ruta)

                if WAKE_WORD in texto:
                    print(f"{Fore.GREEN}[Cortana] ¡Wake word detectado! Estoy atenta, Jefe.{Style.RESET_ALL}")
                    return True

            except sr.WaitTimeoutError:
                pass  # Sin audio, seguir esperando
            except Exception as e:
                logger.warning(f"Error en wake word listener: {e}")


def escuchar_comando() -> str:
    """
    Después de detectar el wake word, graba y transcribe el comando completo.
    Retorna el texto del comando.
    """
    recognizer = sr.Recognizer()

    with sr.Microphone(sample_rate=16000) as source:
        print(f"{Fore.YELLOW}[Cortana] Esperando tu orden, Jefe...{Style.RESET_ALL}")
        CortanaState.is_listening = True
        CortanaState.status_text = "Escuchando..."
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        audio = recognizer.listen(source, timeout=10, phrase_time_limit=15)

    CortanaState.is_listening = False

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(audio.get_wav_data())
        ruta = f.name

    texto = _transcribir(ruta)
    print(f"{Fore.WHITE}[Tú] {texto}{Style.RESET_ALL}")
    return texto
