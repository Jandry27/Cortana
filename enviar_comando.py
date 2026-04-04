#!/usr/bin/env python3
import subprocess
import time
import sys

# Comando a enviar
comando = "¿qué hora es en Loja, Ecuador?"

print(f"Enviando comando a Cortana: {comando}")

# Ejecutar Cortana y enviar el comando
proc = subprocess.Popen(
    ["python3", "main.py", "--texto"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    cwd="/Users/jandry/Library/Mobile Documents/com~apple~CloudDocs/Cortana"
)

# Esperar un momento para que Cortana inicie
time.sleep(3)

# Enviar el comando
proc.stdin.write(comando + "\n")
proc.stdin.flush()

# Leer la salida por un tiempo
time.sleep(5)

# Intentar leer algo de la salida
try:
    output, error = proc.communicate(timeout=2)
    print("Salida:", output)
    if error:
        print("Error:", error)
except subprocess.TimeoutExpired:
    proc.terminate()
    print("Cortana está procesando el comando...")
    print("(La respuesta debería escucharse en voz alta)")