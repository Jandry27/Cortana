#!/usr/bin/env python3
# Test para verificar la corrección del error 400

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.brain import pensar

# Test simple para verificar que no hay error 400
print("Probando corrección del error 400...")
try:
    respuesta = pensar("Hola, ¿cómo estás?")
    print(f"Respuesta exitosa: {respuesta[:100]}...")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()