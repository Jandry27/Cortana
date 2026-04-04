# ============================================================
# CORTANA JARVIS - modules/listener.py
# Módulo de Escucha: Wake Word + Captura de Audio + STT Whisper
# ============================================================

import whisper
import sounddevice as sd
import scipy.io.wavfile as wav
import numpy as np
import tempfile
import os
import logging
import queue
import threading
import time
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
    print(f"{Fore.BLUE}[Cortana] En espera... (Di '{WAKE_WORD.upper()}' para activarme){Style.RESET_ALL}")
    
    # Resetear estado gráfico
    CortanaState.is_listening = False
    CortanaState.is_thinking = False
    CortanaState.is_speaking = False
    CortanaState.status_text = "En espera..."
    
    # Configuración de audio
    sample_rate = 16000
    chunk_duration = 3  # segundos por fragmento
    silence_threshold = 0.01  # umbral de silencio
    
    while True:
        try:
            print(f"{Fore.CYAN}[Cortana] Escuchando fragmento de {chunk_duration}s...{Style.RESET_ALL}")
            
            # Grabar fragmento de audio
            audio_data = sd.rec(
                int(chunk_duration * sample_rate),
                samplerate=sample_rate,
                channels=1,
                dtype="int16"
            )
            sd.wait()  # Esperar a que termine la grabación
            
            # Calcular energía del audio
            audio_energy = np.mean(np.abs(audio_data))
            
            # Si hay suficiente energía (no es silencio), procesar
            if audio_energy > silence_threshold:
                print(f"{Fore.YELLOW}[Cortana] Audio detectado (energía: {audio_energy:.4f})...{Style.RESET_ALL}")
                
                # Guardar en archivo temporal
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    wav.write(f.name, sample_rate, audio_data)
                    ruta = f.name
                
                # Transcribir
                texto = _transcribir(ruta)
                os.unlink(ruta)  # Borrar archivo temporal
                
                print(f"{Fore.WHITE}[Cortana] Transcripción: '{texto}'{Style.RESET_ALL}")
                
                # Verificar wake word (búsqueda flexible)
                texto_lower = texto.lower()
                
                # Buscar variaciones de "cortana"
                wake_variations = [
                    WAKE_WORD,
                    WAKE_WORD + " prendete",
                    WAKE_WORD + " prendete",
                    WAKE_WORD + " prende",
                    "oye " + WAKE_WORD,
                    "hola " + WAKE_WORD
                ]
                
                for variation in wake_variations:
                    if variation in texto_lower:
                        print(f"{Fore.GREEN}[Cortana] ¡Wake word detectado! ('{variation}' en '{texto}'){Style.RESET_ALL}")
                        print(f"{Fore.GREEN}[Cortana] ¡Estoy atenta, Jefe!{Style.RESET_ALL}")
                        return True
                
                # También buscar solo la palabra "cortana" en cualquier posición
                if WAKE_WORD in texto_lower:
                    print(f"{Fore.GREEN}[Cortana] ¡Wake word detectado! ('{WAKE_WORD}' en '{texto}'){Style.RESET_ALL}")
                    print(f"{Fore.GREEN}[Cortana] ¡Estoy atenta, Jefe!{Style.RESET_ALL}")
                    return True
            else:
                # Silencio, continuar escuchando
                pass
                
        except KeyboardInterrupt:
            raise
        except Exception as e:
            logger.warning(f"Error en wake word listener: {e}")
            time.sleep(0.5)  # Pequeña pausa antes de reintentar


def escuchar_comando() -> str:
    """
    Después de detectar el wake word, graba y transcribe el comando completo.
    Retorna el texto del comando.
    """
    print(f"{Fore.YELLOW}[Cortana] Esperando tu orden, Jefe...{Style.RESET_ALL}")
    CortanaState.is_listening = True
    CortanaState.status_text = "Escuchando..."
    
    # Configuración de audio
    sample_rate = 16000
    command_duration = 10  # segundos para el comando completo
    silence_threshold = 0.005  # umbral más bajo para comandos
    
    try:
        print(f"{Fore.CYAN}[Cortana] Escuchando comando (hasta {command_duration}s)...{Style.RESET_ALL}")
        
        # Grabar audio del comando
        audio_data = sd.rec(
            int(command_duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="int16"
        )
        sd.wait()  # Esperar a que termine la grabación
        
        CortanaState.is_listening = False
        
        # Guardar en archivo temporal
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            wav.write(f.name, sample_rate, audio_data)
            ruta = f.name
        
        # Transcribir
        texto = _transcribir(ruta)
        os.unlink(ruta)  # Borrar archivo temporal
        
        print(f"{Fore.WHITE}[Tú] {texto}{Style.RESET_ALL}")
        return texto
        
    except Exception as e:
        CortanaState.is_listening = False
        logger.error(f"Error al escuchar comando: {e}")
        return ""
