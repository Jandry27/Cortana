# ============================================================
# CORTANA JARVIS - modules/voice.py
# Módulo de Voz: TTS con edge-tts + preparado para RVC
# ============================================================

import asyncio
import os
import logging
import pygame
import tempfile
import edge_tts
from pathlib import Path
from config.settings import TTS_VOICE, TTS_RATE, TTS_PITCH, AUDIO_OUTPUT_DIR

logger = logging.getLogger("cortana.voice")

# Inicializar pygame para reproducción de audio
pygame.mixer.init()

# Crear directorio de salida si no existe
Path(AUDIO_OUTPUT_DIR).mkdir(parents=True, exist_ok=True)


async def _generar_audio_async(texto: str, ruta_salida: str):
    """Genera el audio usando edge-tts de forma asíncrona."""
    communicate = edge_tts.Communicate(
        text=texto,
        voice=TTS_VOICE,
        rate=TTS_RATE,
        pitch=TTS_PITCH
    )
    await communicate.save(ruta_salida)


def hablar(texto: str, usar_rvc: bool = False):
    """
    Convierte texto a voz y lo reproduce.
    
    Args:
        texto: El texto a convertir en audio
        usar_rvc: Si True, pasa el audio por el modelo RVC (Fase 2)
    """
    if not texto or not str(texto).strip():
        return
    texto = str(texto)

    # Ruta del archivo de audio temporal
    ruta_audio = os.path.join(AUDIO_OUTPUT_DIR, "response.mp3")
    
    logger.info(f"Generando audio JARVIS: '{texto[:50]}...'")

    try:
        # Generar audio con edge-tts
        logger.debug(f"Usando voz: {TTS_VOICE}, rate: {TTS_RATE}, pitch: {TTS_PITCH}")
        asyncio.run(_generar_audio_async(texto, ruta_audio))
        logger.debug(f"Audio generado en: {ruta_audio}")

        # === HOOK PARA RVC (Fase 2) ===
        # Cuando tengas el modelo RVC listo, descomenta esto:
        # if usar_rvc:
        #     ruta_audio = aplicar_rvc(ruta_audio)

        # Reproducir el audio
        _reproducir_audio(ruta_audio)
        logger.info("Audio reproducido exitosamente")

    except Exception as e:
        logger.error(f"Error en TTS: {e}")
        # Fallback a pyttsx3 si edge-tts falla
        logger.warning("Usando fallback pyttsx3")
        _hablar_fallback(texto)


def _reproducir_audio(ruta: str):
    """Reproduce un archivo de audio usando pygame."""
    try:
        pygame.mixer.music.load(ruta)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)
            
        # Liberar el archivo para que no de error de "Permission denied" al sobrescribir
        if hasattr(pygame.mixer.music, 'unload'):
            pygame.mixer.music.unload()
        else:
            # Fallback para versiones antiguas de pygame
            pygame.mixer.quit()
            pygame.mixer.init()
            
    except Exception as e:
        logger.error(f"Error reproduciendo audio: {e}")


def _hablar_fallback(texto: str):
    """TTS de emergencia usando pyttsx3 (offline)."""
    try:
        import pyttsx3
        engine = pyttsx3.init()
        # Buscar una voz en español
        for voice in engine.getProperty("voices"):
            if "spanish" in voice.name.lower() or "es" in voice.id.lower():
                engine.setProperty("voice", voice.id)
                break
        engine.setProperty("rate", 180)
        engine.say(texto)
        engine.runAndWait()
    except Exception as e:
        logger.error(f"Error en fallback TTS: {e}")


# ============================================================
# PREPARACIÓN PARA RVC (Fase 2 - Clonación de Voz)
# ============================================================
# Cuando tengas el modelo RVC de Cortana (.pth) listo, añade aquí:
#
# def aplicar_rvc(ruta_audio_entrada: str) -> str:
#     """
#     Convierte el audio TTS usando el modelo RVC de Cortana.
#     Retorna la ruta del audio convertido.
#     """
#     ruta_salida = ruta_audio_entrada.replace(".mp3", "_rvc.wav")
#     # Llamada al script de inferencia de RVC
#     subprocess.run([
#         "python", "rvc_infer.py",
#         "--input", ruta_audio_entrada,
#         "--output", ruta_salida,
#         "--model", "audio/rvc_models/cortana_es.pth",
#         "--pitch", "0"
#     ])
#     return ruta_salida
