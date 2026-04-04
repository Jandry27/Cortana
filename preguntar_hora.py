#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.brain import pensar
from modules.voice import hablar

# Pregunta sobre la hora en Ecuador Loja
pregunta = "¿Qué hora es en Loja, Ecuador? Por favor responde en español y menciona la hora actual."

print(f"Pregunta: {pregunta}")
print("Procesando con el cerebro de Cortana...")

respuesta = pensar(pregunta)
print(f"\nRespuesta: {respuesta}")
print("\nReproduciendo en voz...")

hablar(respuesta)