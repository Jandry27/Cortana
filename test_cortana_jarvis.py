#!/usr/bin/env python3
"""
Test de integración: Cortana con voz JARVIS
"""

import sys
import os
import asyncio

# Agregar el directorio raíz al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.voice import hablar
from config.settings import TTS_VOICE, TTS_RATE, TTS_PITCH

def test_cortana_responses():
    """Prueba respuestas típicas de Cortana con voz JARVIS"""
    print("🤖 CORTANA JARVIS - Test de Integración")
    print("=" * 60)
    print(f"Configuración de voz: {TTS_VOICE}")
    print(f"Rate: {TTS_RATE}, Pitch: {TTS_PITCH}")
    print("=" * 60)
    
    # Simular diferentes horas del día para probar los saludos
    import datetime
    
    # Obtener hora actual en Ecuador (GMT-5)
    from datetime import timezone, timedelta
    ecuador_tz = timezone(timedelta(hours=-5))
    ahora = datetime.datetime.now(ecuador_tz)
    hora = ahora.hour
    
    print(f"\n⏰ Hora en Ecuador: {ahora.strftime('%H:%M')}")
    
    # Determinar saludo basado en la hora
    if 5 <= hora < 12:
        saludo = "Buenos días, Jefe"
    elif 12 <= hora < 19:
        saludo = "Buenas tardes, Jefe"  
    else:
        saludo = "Buenas noches, Jefe"
    
    print(f"Saludo automático: '{saludo}'")
    
    # Respuestas de Cortana con personalidad JARVIS
    respuestas = [
        saludo,
        "Sistema operativo: Darwin 25.4.0. Todos los sistemas funcionando.",
        "He analizado tu solicitud. Procesando...",
        "Tarea completada con éxito, Jefe.",
        "Preparando diagnóstico del sistema...",
        "Conexión con DeepSeek establecida. Lista para asistir.",
        "Protocolo de seguridad activado. Nivel de amenaza: bajo.",
        "Memoria de sesiones cargada. Continuando operaciones.",
        "He detectado 6 archivos modificados en el repositorio Git.",
        "Sugerencia: Podemos optimizar el rendimiento del sistema.",
    ]
    
    print("\n🎤 Probando respuestas de Cortana con voz JARVIS:")
    print("-" * 60)
    
    print("\n📁 Generando archivos de audio...")
    
    for i, respuesta in enumerate(respuestas, 1):
        print(f"\n{i}. {respuesta}")
        # En lugar de reproducir automáticamente, solo generar
        try:
            hablar(respuesta)
            print("   ✅ Audio generado")
        except Exception as e:
            print(f"   ⚠️  Error: {e}")
    
    print("\n" + "=" * 60)
    print("✅ Test de integración completado.")
    print("\n💡 La voz ahora debería sonar como JARVIS de Iron Man:")
    print("   - Británica (en-GB-ThomasNeural)")
    print("   - Calmada pero profesional (Rate: -12%)")
    print("   - Tono ligeramente bajo (Pitch: -8Hz)")
    print("   - Robótica/clara como un asistente AI")

if __name__ == "__main__":
    test_cortana_responses()