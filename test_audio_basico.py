#!/usr/bin/env python3
# ============================================================
# TEST BÁSICO DE AUDIO
# ============================================================

import sounddevice as sd
import numpy as np
import time
from colorama import Fore, Style

print(f"{Fore.CYAN}=== TEST BÁSICO DE AUDIO ==={Style.RESET_ALL}")

# Listar dispositivos de audio
print(f"{Fore.YELLOW}Dispositivos de audio disponibles:{Style.RESET_ALL}")
print(sd.query_devices())

# Probar grabación básica
print(f"\n{Fore.YELLOW}Probando grabación de 2 segundos...{Style.RESET_ALL}")

try:
    # Configuración
    sample_rate = 16000
    duration = 2
    
    print(f"{Fore.CYAN}Iniciando grabación... Habla ahora!{Style.RESET_ALL}")
    
    # Grabar audio
    audio = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16"
    )
    
    print(f"{Fore.CYAN}Grabando...{Style.RESET_ALL}")
    sd.wait()  # Esperar a que termine
    
    print(f"{Fore.GREEN}✓ Grabación completada{Style.RESET_ALL}")
    
    # Analizar audio
    energia = np.mean(np.abs(audio))
    print(f"{Fore.CYAN}Energía del audio: {energia:.6f}{Style.RESET_ALL}")
    
    if energia > 0.001:
        print(f"{Fore.GREEN}✓ Audio detectado correctamente{Style.RESET_ALL}")
    else:
        print(f"{Fore.RED}⚠ Audio muy bajo o silencio{Style.RESET_ALL}")
        
except Exception as e:
    print(f"{Fore.RED}✗ Error: {e}{Style.RESET_ALL}")

print(f"\n{Fore.CYAN}Test completado.{Style.RESET_ALL}")