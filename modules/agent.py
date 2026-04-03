# ============================================================
# CORTANA JARVIS - modules/agent.py
# Herramientas de Ejecución de Comando (Function Calling Tools)
# ============================================================

import os
import subprocess
import logging
import concurrent.futures
import json

logger = logging.getLogger("cortana.agent")

# ---- DEFNICIÓN DE HERRAMIENTAS PARA LA IA ----
# Esto se envía a DeepSeek para que sepa exactamente qué parámetros tiene permitidos enviar.

AGENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "ejecutar_powershell",
            "description": "Ejecuta un comando en la terminal PowerShell de Windows y devuelve el output de la consola y errores. Úsalo para instalar dependencias, listar archivos, mover carpetas, o correr scripts (ej: python mi_script.py).",
            "parameters": {
                "type": "object",
                "properties": {
                    "comando": {"type": "string", "description": "El comando PowerShell a ejecutar (ej: 'dir', 'python main.py', 'pip install requests')."}
                },
                "required": ["comando"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "escribir_archivo",
            "description": "Crea o sobrescribe un archivo en el disco duro con un nuevo contenido.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta_archivo": {"type": "string", "description": "Ruta relativa o absoluta del archivo (ej: 'scripts/nuevo_script.py')."},
                    "contenido": {"type": "string", "description": "Contenido completo que se escribirá dentro del archivo."}
                },
                "required": ["ruta_archivo", "contenido"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "leer_archivo",
            "description": "Devuelve el contenido completo de un archivo en formato de texto.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta_archivo": {"type": "string", "description": "Ruta del archivo a leer (ej: 'main.py')."}
                },
                "required": ["ruta_archivo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "coordinar_subagentes",
            "description": "El paralelismo es tu superpoder. Permite instanciar múltiples IA Sub-Agentes clónicos en diferentes hilos al mismo tiempo para investigar tareas independientes o escribir pequeños bloques de texto, consolidando resultados muy veloces. OJO: Los sub-agentes no tienen permisos para editar archivos o usar consolas, por tanto, dales textos o extractos de código directamente insertados en la descripción de su tarea.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tareas": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Lista de misiones distintas (ej: ['Haz un analizador semántico en java para este texto', 'Diseñame una estructura UML de red sobre esto otro'])."
                    }
                },
                "required": ["tareas"],
            },
        },
    }
]


# ---- IMPLEMENTACIÓN REAL DE LAS HERRAMIENTAS EN LA PC ----

def leer_archivo(ruta_archivo: str) -> str:
    logger.info(f"Herramienta ejecutada: leer_archivo({ruta_archivo})")
    print(f"[{ruta_archivo}] Leyendo archivo...")
    try:
        if not os.path.exists(ruta_archivo):
            return f"[ERROR] El archivo '{ruta_archivo}' no existe."
        with open(ruta_archivo, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"[ERROR] Fallo al intentar leer: {str(e)}"

def escribir_archivo(ruta_archivo: str, contenido: str) -> str:
    logger.info(f"Herramienta ejecutada: escribir_archivo({ruta_archivo})")
    print(f"[{ruta_archivo}] Escribiendo modificaciones...")
    try:
        # Si la ruta incluye directorios que no existen, crearlos
        directorio = os.path.dirname(ruta_archivo)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio)
            
        with open(ruta_archivo, 'w', encoding='utf-8') as f:
            f.write(contenido)
        return f"[EXITO] Archivo '{ruta_archivo}' sobrescrito correctamente."
    except Exception as e:
        return f"[ERROR] Fallo al escribir archivo: {str(e)}"

def ejecutar_powershell(comando: str) -> str:
    logger.info(f"Herramienta ejecutada: ejecutar_powershell({comando})")
    print(f"[PowerShell] Ejecutando: {comando}")
    try:
        result = subprocess.run(
            ["powershell", "-Command", comando],
            capture_output=True,
            text=True,
            shell=True 
        )
        output = result.stdout.strip()
        error = result.stderr.strip()
        
        # Combinamos la salida estándar y los errores
        res = ""
        if output: res += f"[OUTPUT]\n{output}\n"
        if error: res += f"[ERROR]\n{error}\n"
        if not res: res = "[EXITO] Comando ejecutado sin salida en consola."
        
        return res
    except Exception as e:
        return f"[ERROR DEL SISTEMA] {str(e)}"

def coordinar_subagentes(tareas: list) -> str:
    logger.info(f"Modo Swarm Activado: {len(tareas)} sub-agentes despachados.")
    print(f"[Swarm-Coordinator] Levantando {len(tareas)} neuronas paralelas de DeepSeek...")
    from config.settings import LLM_MODEL, LLM_BASE_URL, LLM_API_KEY
    from openai import OpenAI
    
    _cliente_temp = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)
    
    def _run_worker(tarea: str):
        try:
            res = _cliente_temp.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": "Eres un Worker de Investigación Rápida. Eres veloz, extremadamente técnico y regresas solo bloques limpios y descubrimientos crudos según te ordene la mente principal."},
                    {"role": "user", "content": tarea}
                ]
            )
            return res.choices[0].message.content.strip()
        except Exception as e:
            return f"Error: {e}"

    resultados = []
    # Lanzar la invocación multihilo
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(tareas), 10)) as exc:
        mapa_workers = {exc.submit(_run_worker, t): t for t in tareas}
        for j, futuro in enumerate(concurrent.futures.as_completed(mapa_workers), 1):
            resultado_bruto = futuro.result()
            resultados.append(f"### Sub-Reporte Worker [{j}] ###\n{resultado_bruto}\n")
    
    print("[Swarm-Coordinator] Síntesis recolectada exitosamente.")
    return "\n".join(resultados)

# ---- DICCIONARIO DE MÉTODOS PARA LLAMADA DINÁMICA ----
HERRAMIENTAS_EJECUTABLES = {
    "ejecutar_powershell": ejecutar_powershell,
    "escribir_archivo": escribir_archivo,
    "leer_archivo": leer_archivo,
    "coordinar_subagentes": coordinar_subagentes
}
