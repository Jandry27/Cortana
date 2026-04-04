#!/usr/bin/env python3
# ============================================================
# TEST DE WAKE WORD - Diagnóstico del problema de activación
# ============================================================

import speech_recognition as sr
import whisper
import sounddevice as sd
import scipy.io.wavfile as wav
import numpy as np
import tempfile
import os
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

def test_wake_word_directo():
    """Prueba directa del wake word sin límites estrictos."""
    recognizer = sr.Recognizer()
    
    # Configuración más sensible
    recognizer.energy_threshold = 200  # Más bajo
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 0.8   # Más sensible a pausas
    
    print(f"\n{Fore.YELLOW}=== TEST DE WAKE WORD ==={Style.RESET_ALL}")
    print(f"{Fore.CYAN}Di 'Cortana' o 'Cortana préndete' para probar...{Style.RESET_ALL}")
    print(f"{Fore.CYAN}Presiona Ctrl+C para salir{Style.RESET_ALL}\n")
    
    with sr.Microphone(sample_rate=16000) as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)
        
        while True:
            try:
                print(f"{Fore.BLUE}[Test] Escuchando...{Style.RESET_ALL}")
                
                # Escuchar con tiempo más largo
                audio = recognizer.listen(source, timeout=10, phrase_time_limit=5)
                
                # Guardar audio
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    f.write(audio.get_wav_data())
                    ruta = f.name
                
                # Transcribir
                texto = transcribir_audio(ruta)
                os.unlink(ruta)  # Borrar archivo
                
                print(f"{Fore.WHITE}[Transcripción] {texto}{Style.RESET_ALL}")
                
                # Verificar wake word
                if "cortana" in texto:
                    print(f"{Fore.GREEN}✓ ¡WAKE WORD DETECTADO!{Style.RESET_ALL}")
                    print(f"{Fore.GREEN}Texto completo: '{texto}'{Style.RESET_ALL}")
                    
                    # Mostrar qué parte contiene "cortana"
                    palabras = texto.split()
                    for i, palabra in enumerate(palabras):
                        if "cortana" in palabra:
                            print(f"{Fore.GREEN}Palabra {i+1}: '{palabra}' (CONTRAÍDA){Style.RESET_ALL}")
                else:
                    print(f"{Fore.RED}✗ No se detectó 'cortana' en el texto{Style.RESET_ALL}")
                    
            except sr.WaitTimeoutError:
                print(f"{Fore.YELLOW}[Test] Timeout - no se detectó audio{Style.RESET_ALL}")
            except KeyboardInterrupt:
                print(f"\n{Fore.CYAN}[Test] Test finalizado.{Style.RESET_ALL}")
                break
            except Exception as e:
                print(f"{Fore.RED}[Error] {e}{Style.RESET_ALL}")

def test_umbral_energia():
    """Prueba diferentes umbrales de energía."""
    print(f"\n{Fore.YELLOW}=== TEST DE UMBRALES DE ENERGÍA ==={Style.RESET_ALL}")
    
    recognizer = sr.Recognizer()
    
    with sr.Microphone(sample_rate=16000) as source:
        print(f"{Fore.CYAN}Midiendo ruido ambiente...{Style.RESET_ALL}")
        recognizer.adjust_for_ambient_noise(source, duration=2)
        
        print(f"{Fore.CYAN}Umbral actual: {recognizer.energy_threshold}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Di algo para medir el nivel...{Style.RESET_ALL}")
        
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=2)
            energia = audio.get_energy()
            print(f"{Fore.GREEN}Energía detectada: {energia}{Style.RESET_ALL}")
            
            if energia < 100:
                print(f"{Fore.RED}⚠ Energía muy baja. Intenta hablar más fuerte.{Style.RESET_ALL}")
            elif energia < 300:
                print(f"{Fore.YELLOW}⚠ Energía moderada. Considera bajar el umbral.{Style.RESET_ALL}")
            else:
                print(f"{Fore.GREEN}✓ Energía buena.{Style.RESET_ALL}")
                
        except Exception as e:
            print(f"{Fore.RED}Error: {e}{Style.RESET_ALL}")

if __name__ == "__main__":
    print(f"{Fore.CYAN}=== DIAGNÓSTICO DE WAKE WORD CORTANA ==={Style.RESET_ALL}")
    
    # Test 1: Umbrales de energía
    test_umbral_energia()
    
    # Test 2: Wake word directo
    test_wake_word_directo()