#!/usr/bin/env python3
# ============================================================
# TEST SIMPLIFICADO DE WAKE WORD
# ============================================================

import whisper
import sounddevice as sd
import scipy.io.wavfile as wav
import numpy as np
import tempfile
import os
import time
from colorama import Fore, Style

# Cargar modelo Whisper
print(f"{Fore.CYAN}[Test] Cargando modelo Whisper...{Style.RESET_ALL}")
model = whisper.load_model("base")
print(f"{Fore.GREEN}[Test] Modelo listo.{Style.RESET_ALL}")

def transcribir_audio(ruta_audio):
    """Transcribe audio usando Whisper."""
    resultado = model.transcribe(ruta_audio, language="es", fp16=False)
    texto = resultado["text"].strip().lower()
    return texto

def test_wake_simple():
    """Prueba simple del wake word."""
    sample_rate = 16000
    chunk_duration = 3
    wake_word = "cortana"
    
    print(f"\n{Fore.YELLOW}=== TEST SIMPLIFICADO DE WAKE WORD ==={Style.RESET_ALL}")
    print(f"{Fore.CYAN}Di 'Cortana' o 'Cortana préndete'...{Style.RESET_ALL}")
    print(f"{Fore.CYAN}Presiona Ctrl+C para salir{Style.RESET_ALL}\n")
    
    while True:
        try:
            print(f"{Fore.BLUE}[Test] Grabando {chunk_duration}s...{Style.RESET_ALL}")
            
            # Grabar audio
            audio = sd.rec(
                int(chunk_duration * sample_rate),
                samplerate=sample_rate,
                channels=1,
                dtype="int16"
            )
            sd.wait()
            
            # Calcular energía
            energia = np.mean(np.abs(audio))
            print(f"{Fore.CYAN}[Test] Energía: {energia:.6f}{Style.RESET_ALL}")
            
            if energia > 0.01:  # Si hay audio significativo
                # Guardar y transcribir
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    wav.write(f.name, sample_rate, audio)
                    ruta = f.name
                
                texto = transcribir_audio(ruta)
                os.unlink(ruta)
                
                print(f"{Fore.WHITE}[Test] Transcripción: '{texto}'{Style.RESET_ALL}")
                
                # Buscar wake word
                if wake_word in texto:
                    print(f"{Fore.GREEN}✓ ¡WAKE WORD DETECTADO!{Style.RESET_ALL}")
                    print(f"{Fore.GREEN}Texto: '{texto}'{Style.RESET_ALL}")
                    return True
                else:
                    print(f"{Fore.RED}✗ No se detectó '{wake_word}'{Style.RESET_ALL}")
            else:
                print(f"{Fore.YELLOW}[Test] Silencio detectado{Style.RESET_ALL}")
                
            time.sleep(0.5)
            
        except KeyboardInterrupt:
            print(f"\n{Fore.CYAN}[Test] Test finalizado.{Style.RESET_ALL}")
            break
        except Exception as e:
            print(f"{Fore.RED}[Error] {e}{Style.RESET_ALL}")
            time.sleep(1)

if __name__ == "__main__":
    test_wake_simple()