# ============================================================
# CORTANA JARVIS - test_modulos.py
# Script para probar cada módulo por separado
# ============================================================

from colorama import init, Fore, Style
init(autoreset=True)

def test_voz():
    """Prueba que edge-tts y pygame funcionen."""
    print(f"{Fore.CYAN}Probando módulo de VOZ...{Style.RESET_ALL}")
    from modules.voice import hablar
    hablar("Sistema de voz operativo. Estoy lista, Jefe.")
    print(f"{Fore.GREEN}✓ VOZ OK{Style.RESET_ALL}")

def test_cerebro():
    """Prueba el LLM (requiere servidor LLM activo)."""
    print(f"{Fore.CYAN}Probando módulo CEREBRO...{Style.RESET_ALL}")
    from modules.brain import pensar
    respuesta = pensar("¿Cuál es tu nombre y qué puedes hacer?")
    print(f"{Fore.WHITE}Respuesta: {respuesta}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}✓ CEREBRO OK{Style.RESET_ALL}")

def test_manos():
    """Prueba el control del sistema."""
    print(f"{Fore.CYAN}Probando módulo MANOS...{Style.RESET_ALL}")
    from modules.hands import detectar_intencion
    # Prueba: abrir calculadora
    ejecutado, resultado = detectar_intencion("abre la calculadora")
    print(f"Ejecutado: {ejecutado} | Resultado: {resultado}")
    print(f"{Fore.GREEN}✓ MANOS OK{Style.RESET_ALL}")

def test_microfono():
    """Prueba la captura de audio del micrófono."""
    print(f"{Fore.CYAN}Probando MICRÓFONO (habla por 3 segundos)...{Style.RESET_ALL}")
    import sounddevice as sd
    import numpy as np
    audio = sd.rec(int(3 * 16000), samplerate=16000, channels=1, dtype="int16")
    sd.wait()
    volumen = np.abs(audio).mean()
    print(f"Volumen promedio detectado: {volumen:.1f}")
    if volumen > 100:
        print(f"{Fore.GREEN}✓ MICRÓFONO OK{Style.RESET_ALL}")
    else:
        print(f"{Fore.YELLOW}⚠ Audio muy bajo. Revisa el micrófono.{Style.RESET_ALL}")

if __name__ == "__main__":
    print(f"\n{Fore.CYAN}=== TEST DE MÓDULOS CORTANA ==={Style.RESET_ALL}\n")
    
    import sys
    tests = {
        "voz":    test_voz,
        "cerebro": test_cerebro,
        "manos":  test_manos,
        "mic":    test_microfono,
    }
    
    if len(sys.argv) > 1 and sys.argv[1] in tests:
        tests[sys.argv[1]]()
    else:
        print("Uso: python test_modulos.py [voz|cerebro|manos|mic]")
        print("\nEjemplos:")
        for k in tests:
            print(f"  python test_modulos.py {k}")
