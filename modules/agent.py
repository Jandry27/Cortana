# ============================================================
# CORTANA JARVIS - modules/agent.py
# 🔧 Herramientas de Ejecución — 19 Tool Functions
# Porteado completo del toolkit de Claurst (Claude Code)
# ============================================================
# Herramientas:
#   1.  ejecutar_shell     — Shell multiplataforma con estado persistente
#   2.  leer_archivo       — Lectura con rangos de líneas
#   3.  escribir_archivo   — Creación de archivos nuevos
#   4.  editar_archivo     — Edición por reemplazo exacto (old→new)
#   5.  buscar_grep        — Búsqueda regex recursiva  
#   6.  buscar_glob        — Buscar archivos por patrón
#   7.  buscar_web         — DuckDuckGo search
#   8.  descargar_url      — Fetch de URLs (HTML→texto)
#   9.  listar_directorio  — Listar contenido de directorio
#  10.  editar_notebook    — Edición de Jupyter notebooks
#  11.  crear_tarea_fondo  — Subprocesos en background
#  12.  listar_tareas      — Ver tareas activas
#  13.  ver_tarea          — Output de tarea específica
#  14.  parar_tarea        — Detener tarea en background
#  15.  escribir_todos     — Lista de TODOs persistente
#  16.  buscar_herramientas— Buscar herramientas disponibles
#  17.  coordinar_subagentes— Multi-agente con workers paralelos
#  18.  dormir             — Pausa deliberada
#  19.  info_proyecto      — Analizar contexto del proyecto
# ============================================================

import os
import re
import sys
import json
import time
import glob as glob_module
import subprocess
import platform
import logging
import concurrent.futures
import urllib.request
import urllib.parse
from pathlib import Path
from html.parser import HTMLParser

from modules.bash_classifier import classify_bash_command, is_command_blocked, get_shell_command, RiskLevel
from modules.task_manager import TASK_STORE
from modules.context_analyzer import analizar_proyecto

logger = logging.getLogger("cortana.agent")

# ---- ESTADO PERSISTENTE DEL SHELL ----
_shell_cwd = None       # Directorio de trabajo actual del shell
_shell_env = {}          # Variables de entorno persistentes entre invocaciones

# ---- TODO LIST ----
_todo_list = []          # Lista de TODOs de la sesión

# ---- DIRECTORIO BASE ----
def _get_base_dir():
    """Retorna el directorio base de Cortana (multiplataforma)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WORKING_DIRECTORY = _get_base_dir()


# ============================================================
# 1. EJECUTAR SHELL (Bash / Zsh / PowerShell)
# ============================================================
def ejecutar_shell(comando: str, timeout: int = 120, descripcion: str = "", en_background: bool = False) -> str:
    """
    Ejecuta un comando en la terminal del sistema.
    Soporta: macOS (zsh), Linux (bash), Windows (PowerShell).
    Mantiene el cwd entre invocaciones.
    """
    global _shell_cwd, _shell_env
    
    logger.info(f"Herramienta ejecutada: ejecutar_shell({comando})")
    print(f"[Shell] Ejecutando: {comando}")

    # Seguridad: verificar si el comando está bloqueado
    blocked, reason = is_command_blocked(comando)
    if blocked:
        logger.warning(f"COMANDO BLOQUEADO: {comando}")
        return f"[BLOQUEADO] {reason}"

    # Clasificación de riesgo (informativa)
    risk = classify_bash_command(comando)
    if risk == RiskLevel.HIGH:
        print(f"[Shell] ⚠️ Comando de riesgo ALTO: {comando}")

    # Si se pide background, delegar al TaskManager
    if en_background:
        cwd = _shell_cwd or _get_base_dir()
        task = TASK_STORE.create_task(comando, cwd=cwd, timeout=timeout)
        return f"[BACKGROUND] Tarea iniciada.\nID: {task.task_id}\nComando: {comando}\nPID: {task.pid}"

    # Shell y flag según SO
    shell, flag = get_shell_command()

    # Directorio de trabajo
    cwd = _shell_cwd or _get_base_dir()

    try:
        result = subprocess.run(
            [shell, flag, comando],
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=timeout,
            env={**os.environ, **_shell_env} if _shell_env else None,
        )

        output = result.stdout.strip()
        error = result.stderr.strip()

        # Detectar cambios de directorio (cd)
        if re.match(r"^\s*cd\s+", comando):
            # Resolver el nuevo cwd
            try:
                new_cwd_result = subprocess.run(
                    [shell, flag, f"{comando} && pwd"],
                    capture_output=True, text=True, cwd=cwd, timeout=5,
                    env={**os.environ, **_shell_env} if _shell_env else None,
                )
                if new_cwd_result.returncode == 0:
                    _shell_cwd = new_cwd_result.stdout.strip().splitlines()[-1]
            except Exception:
                pass

        # Detectar exports
        export_matches = re.findall(r'export\s+([A-Za-z_]\w*)=(["\']?)(.+?)\2\s*$', comando, re.MULTILINE)
        for key, _, val in export_matches:
            _shell_env[key] = val

        # Combinar salida
        res = ""
        if output:
            res += f"[OUTPUT]\n{output}\n"
        if error:
            res += f"[STDERR]\n{error}\n"
        if result.returncode != 0:
            res += f"[EXIT CODE: {result.returncode}]\n"
        if not res:
            res = "[ÉXITO] Comando ejecutado sin salida en consola."

        # Truncar output muy largo (>100KB como Claurst)
        MAX_OUTPUT = 100_000
        if len(res) > MAX_OUTPUT:
            half = MAX_OUTPUT // 2
            res = f"{res[:half]}\n\n... ({len(res) - MAX_OUTPUT} caracteres truncados) ...\n\n{res[-half:]}"

        return res

    except subprocess.TimeoutExpired:
        return f"[TIMEOUT] El comando excedió {timeout} segundos."
    except Exception as e:
        return f"[ERROR DEL SISTEMA] {str(e)}"


# ============================================================
# 2. LEER ARCHIVO (con rangos de líneas)
# ============================================================
def leer_archivo(ruta_archivo: str, linea_inicio: int = None, linea_fin: int = None) -> str:
    """Lee un archivo. Opcionalmente solo un rango de líneas."""
    logger.info(f"Herramienta ejecutada: leer_archivo({ruta_archivo})")
    
    # Resolver ruta relativa desde el directorio base
    if not os.path.isabs(ruta_archivo):
        ruta_archivo = os.path.join(_shell_cwd or _get_base_dir(), ruta_archivo)
    
    try:
        if not os.path.exists(ruta_archivo):
            return f"[ERROR] El archivo '{ruta_archivo}' no existe."
        
        with open(ruta_archivo, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.readlines()

        total = len(lines)
        
        if linea_inicio is not None or linea_fin is not None:
            start = max(1, linea_inicio or 1) - 1  # 1-indexed → 0-indexed
            end = min(total, linea_fin or total)
            selected = lines[start:end]
            header = f"[{ruta_archivo}] Líneas {start+1}-{end} de {total}:\n"
            # Número de línea + contenido
            numbered = ""
            for i, line in enumerate(selected, start + 1):
                numbered += f"{i:>5} | {line}"
            return header + numbered
        else:
            # Archivo completo (limitar a 2000 líneas)
            if total > 2000:
                lines = lines[:2000]
                truncated = f"\n... ({total - 2000} líneas adicionales no mostradas)"
            else:
                truncated = ""
            
            numbered = ""
            for i, line in enumerate(lines, 1):
                numbered += f"{i:>5} | {line}"
            return f"[{ruta_archivo}] ({total} líneas total):\n{numbered}{truncated}"

    except Exception as e:
        return f"[ERROR] Fallo al leer: {str(e)}"


# ============================================================
# 3. ESCRIBIR ARCHIVO
# ============================================================
def escribir_archivo(ruta_archivo: str, contenido: str) -> str:
    """Crea o sobrescribe un archivo completo."""
    logger.info(f"Herramienta ejecutada: escribir_archivo({ruta_archivo})")
    print(f"[Archivo] Escribiendo: {ruta_archivo}")

    if not os.path.isabs(ruta_archivo):
        ruta_archivo = os.path.join(_shell_cwd or _get_base_dir(), ruta_archivo)

    try:
        directorio = os.path.dirname(ruta_archivo)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio)
        
        with open(ruta_archivo, 'w', encoding='utf-8') as f:
            f.write(contenido)
        
        lineas = contenido.count('\n') + 1
        return f"[ÉXITO] Archivo '{ruta_archivo}' escrito correctamente ({lineas} líneas)."
    except Exception as e:
        return f"[ERROR] Fallo al escribir archivo: {str(e)}"


# ============================================================
# 4. EDITAR ARCHIVO (reemplazo exacto old→new)
# ============================================================
def editar_archivo(ruta_archivo: str, texto_viejo: str, texto_nuevo: str, reemplazar_todo: bool = False) -> str:
    """
    Edición quirúrgica: reemplaza un string exacto por otro dentro de un archivo.
    El texto_viejo DEBE existir en el archivo y ser único (a menos que reemplazar_todo=True).
    Porteado del FileEditTool de Claurst.
    """
    logger.info(f"Herramienta ejecutada: editar_archivo({ruta_archivo})")
    print(f"[Archivo] Editando: {ruta_archivo}")

    if not os.path.isabs(ruta_archivo):
        ruta_archivo = os.path.join(_shell_cwd or _get_base_dir(), ruta_archivo)

    try:
        if not os.path.exists(ruta_archivo):
            return f"[ERROR] El archivo '{ruta_archivo}' no existe. Usa escribir_archivo para crear uno nuevo."

        with open(ruta_archivo, 'r', encoding='utf-8') as f:
            contenido = f.read()

        if texto_viejo == texto_nuevo:
            return "[ERROR] texto_viejo y texto_nuevo deben ser diferentes."

        count = contenido.count(texto_viejo)

        if count == 0:
            # Dar contexto para debug
            return (
                f"[ERROR] texto_viejo NO encontrado en {ruta_archivo}. "
                f"Asegúrate de que coincide exactamente, incluyendo espacios e indentación. "
                f"Primero lee el archivo para ver el contenido actual."
            )

        if count > 1 and not reemplazar_todo:
            return (
                f"[ERROR] texto_viejo aparece {count} veces en {ruta_archivo}. "
                f"Proporciona más contexto para hacerlo único, o usa reemplazar_todo=True."
            )

        # Realizar reemplazo
        if reemplazar_todo:
            nuevo_contenido = contenido.replace(texto_viejo, texto_nuevo)
            reemplazos = count
        else:
            nuevo_contenido = contenido.replace(texto_viejo, texto_nuevo, 1)
            reemplazos = 1

        with open(ruta_archivo, 'w', encoding='utf-8') as f:
            f.write(nuevo_contenido)

        return f"[ÉXITO] Editado '{ruta_archivo}' ({reemplazos} reemplazo{'s' if reemplazos > 1 else ''})."

    except Exception as e:
        return f"[ERROR] Fallo al editar archivo: {str(e)}"


# ============================================================
# 5. BUSCAR GREP (búsqueda regex recursiva)
# ============================================================
def buscar_grep(patron: str, ruta: str = None, tipo_archivo: str = None, 
                modo: str = "contenido", contexto: int = 0, 
                case_insensitive: bool = False, limite: int = 50) -> str:
    """
    Búsqueda regex recursiva en archivos (como ripgrep).
    Porteado del GrepTool de Claurst.
    """
    logger.info(f"Herramienta ejecutada: buscar_grep({patron})")

    search_path = ruta or (_shell_cwd or _get_base_dir())
    if not os.path.isabs(search_path):
        search_path = os.path.join(_shell_cwd or _get_base_dir(), search_path)

    # Extensiones por tipo
    EXT_MAP = {
        "python": [".py", ".pyi"], "py": [".py", ".pyi"],
        "javascript": [".js", ".jsx", ".mjs"], "js": [".js", ".jsx", ".mjs"],
        "typescript": [".ts", ".tsx"], "ts": [".ts", ".tsx"],
        "rust": [".rs"], "rs": [".rs"],
        "go": [".go"],
        "java": [".java"],
        "c": [".c", ".h"], "cpp": [".cpp", ".hpp", ".cc"],
        "html": [".html", ".htm"],
        "css": [".css", ".scss", ".sass"],
        "json": [".json"],
        "yaml": [".yaml", ".yml"], "yml": [".yaml", ".yml"],
        "md": [".md"], "markdown": [".md"],
        "sh": [".sh", ".bash", ".zsh"], "shell": [".sh", ".bash", ".zsh"],
    }
    filter_exts = EXT_MAP.get(tipo_archivo, []) if tipo_archivo else []

    # Directorios a ignorar
    skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "target", "build", "dist"}

    flags = re.IGNORECASE if case_insensitive else 0
    try:
        regex = re.compile(patron, flags)
    except re.error as e:
        return f"[ERROR] Regex inválido: {e}"

    results = []
    match_count = 0

    # Si es un archivo único
    if os.path.isfile(search_path):
        return _grep_file(search_path, regex, modo, contexto, limite)

    # Recorrer directorio
    for root, dirs, files in os.walk(search_path):
        dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith('.')]
        
        for fname in files:
            if match_count >= limite:
                break
            
            fpath = os.path.join(root, fname)
            ext = os.path.splitext(fname)[1].lower()

            # Filtro de tipo
            if filter_exts and ext not in filter_exts:
                continue

            # Solo archivos de texto (skip binarios)
            try:
                with open(fpath, 'r', encoding='utf-8', errors='strict') as f:
                    lines = f.readlines()
            except (UnicodeDecodeError, PermissionError, OSError):
                continue

            matching = [(i, line.rstrip()) for i, line in enumerate(lines) if regex.search(line)]

            if not matching:
                continue

            rel_path = os.path.relpath(fpath, search_path)

            if modo == "archivos":
                results.append(rel_path)
                match_count += 1
            elif modo == "conteo":
                results.append(f"{rel_path}: {len(matching)} coincidencias")
                match_count += 1
            else:  # contenido
                for line_idx, line_text in matching:
                    if match_count >= limite:
                        break
                    # Líneas de contexto
                    start = max(0, line_idx - contexto)
                    end = min(len(lines), line_idx + contexto + 1)
                    for ci in range(start, end):
                        marker = ">" if ci == line_idx else " "
                        results.append(f"{rel_path}:{ci+1}{marker} {lines[ci].rstrip()}")
                    if contexto > 0:
                        results.append("--")
                    match_count += 1

        if match_count >= limite:
            break

    if not results:
        return f"No se encontraron coincidencias para '{patron}' en {search_path}"

    output = "\n".join(results)
    if match_count >= limite:
        output += f"\n\n... (limitado a {limite} resultados)"
    return output


def _grep_file(fpath, regex, modo, contexto, limite):
    """Grep en un solo archivo."""
    try:
        with open(fpath, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
    except Exception as e:
        return f"[ERROR] No se pudo leer {fpath}: {e}"

    matching = [(i, line.rstrip()) for i, line in enumerate(lines) if regex.search(line)]
    if not matching:
        return f"No se encontraron coincidencias en {fpath}"

    if modo == "archivos":
        return fpath
    if modo == "conteo":
        return f"{fpath}: {len(matching)} coincidencias"

    results = []
    for line_idx, line_text in matching[:limite]:
        start = max(0, line_idx - contexto)
        end = min(len(lines), line_idx + contexto + 1)
        for ci in range(start, end):
            results.append(f"{ci+1}: {lines[ci].rstrip()}")
        if contexto > 0:
            results.append("--")
    return "\n".join(results)


# ============================================================
# 6. BUSCAR GLOB (buscar archivos por patrón)
# ============================================================
def buscar_glob(patron: str, ruta: str = None) -> str:
    """
    Busca archivos que coincidan con un patrón glob recursivo.
    Porteado del GlobTool de Claurst.
    """
    logger.info(f"Herramienta ejecutada: buscar_glob({patron})")

    base = ruta or (_shell_cwd or _get_base_dir())
    if not os.path.isabs(base):
        base = os.path.join(_shell_cwd or _get_base_dir(), base)

    full_pattern = os.path.join(base, patron)
    matches = glob_module.glob(full_pattern, recursive=True)

    # Filtrar directorios ignorados
    skip = {".git", "node_modules", "__pycache__", ".venv", "target", "build", "dist"}
    filtered = []
    for m in matches:
        parts = Path(m).parts
        if not any(p in skip for p in parts):
            filtered.append(os.path.relpath(m, base))

    if not filtered:
        return f"No se encontraron archivos que coincidan con '{patron}'"

    # Limitar a 200 resultados
    total = len(filtered)
    if total > 200:
        filtered = filtered[:200]
    
    output = "\n".join(sorted(filtered))
    if total > 200:
        output += f"\n\n... ({total - 200} resultados más)"
    return f"[{total} archivos encontrados]\n{output}"


# ============================================================
# 7. BUSCAR WEB (DuckDuckGo)
# ============================================================
def buscar_web(consulta: str, num_resultados: int = 5) -> str:
    """
    Busca en la web usando DuckDuckGo Instant Answer API.
    Porteado del WebSearchTool de Claurst.
    """
    logger.info(f"Herramienta ejecutada: buscar_web({consulta})")
    print(f"[Web Search] Buscando: {consulta}")

    try:
        query_encoded = urllib.parse.quote_plus(consulta)
        url = f"https://api.duckduckgo.com/?q={query_encoded}&format=json&no_html=1&skip_disambig=1"

        req = urllib.request.Request(url, headers={"User-Agent": "Cortana/2.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        output = ""
        count = 0

        # Abstract (respuesta principal)
        abstract = data.get("Abstract", "")
        if abstract:
            source = data.get("AbstractSource", "")
            abs_url = data.get("AbstractURL", "")
            output += f"**{source}**\n{abstract}\nURL: {abs_url}\n\n"
            count += 1

        # Related topics
        topics = data.get("RelatedTopics", [])
        for topic in topics[:num_resultados - count]:
            text = topic.get("Text", "")
            first_url = topic.get("FirstURL", "")
            if text:
                output += f"- {text}\n  {first_url}\n\n"

        if not output:
            return f"No se encontraron resultados instantáneos para '{consulta}'. Intenta reformular la búsqueda."
        
        return output.strip()

    except Exception as e:
        return f"[ERROR] Fallo en búsqueda web: {str(e)}"


# ============================================================
# 8. DESCARGAR URL (WebFetch)
# ============================================================
class _HTMLToText(HTMLParser):
    """Parser simple para convertir HTML a texto plano."""
    def __init__(self):
        super().__init__()
        self._text = []
        self._skip = False
    
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'nav', 'footer', 'header'):
            self._skip = True
    
    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'nav', 'footer', 'header'):
            self._skip = False
        if tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li'):
            self._text.append('\n')
    
    def handle_data(self, data):
        if not self._skip:
            self._text.append(data.strip())
    
    def get_text(self):
        return ' '.join(self._text)


def descargar_url(url: str, max_chars: int = 20000) -> str:
    """
    Descarga una URL y convierte su contenido a texto plano.
    Porteado del WebFetchTool de Claurst.
    """
    logger.info(f"Herramienta ejecutada: descargar_url({url})")
    print(f"[WebFetch] Descargando: {url}")

    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; Cortana/2.0)",
            "Accept": "text/html,application/xhtml+xml,text/plain,*/*",
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read(500_000)  # Máx 500KB
            
            # Detectar encoding
            encoding = "utf-8"
            if "charset=" in content_type:
                encoding = content_type.split("charset=")[-1].split(";")[0].strip()
            
            text = raw.decode(encoding, errors='replace')

        # Si es HTML, convertir a texto
        if "html" in content_type.lower():
            parser = _HTMLToText()
            parser.feed(text)
            text = parser.get_text()

        # Limpiar espacios múltiples
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)

        if len(text) > max_chars:
            text = text[:max_chars] + f"\n\n... ({len(text) - max_chars} caracteres truncados)"

        return f"[URL: {url}]\n{text.strip()}"

    except Exception as e:
        return f"[ERROR] Fallo al descargar {url}: {str(e)}"


# ============================================================
# 9. LISTAR DIRECTORIO
# ============================================================
def listar_directorio(ruta: str = None, profundidad: int = 2) -> str:
    """Lista el contenido de un directorio en forma de árbol."""
    logger.info(f"Herramienta ejecutada: listar_directorio({ruta})")

    base = ruta or (_shell_cwd or _get_base_dir())
    if not os.path.isabs(base):
        base = os.path.join(_shell_cwd or _get_base_dir(), base)

    if not os.path.isdir(base):
        return f"[ERROR] '{base}' no es un directorio válido."

    skip = {".git", "node_modules", "__pycache__", ".venv", "venv", "target", "build", "dist"}
    lines = [f"[{base}/]"]

    def _tree(path, prefix, depth):
        if depth >= profundidad or len(lines) > 100:
            return
        try:
            entries = sorted(Path(path).iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
        except PermissionError:
            return
        entries = [e for e in entries if e.name not in skip and not e.name.startswith('.')]
        for i, entry in enumerate(entries):
            if len(lines) > 100:
                lines.append(f"{prefix}... (más archivos)")
                return
            is_last = i == len(entries) - 1
            connector = "└── " if is_last else "├── "
            suffix = "/" if entry.is_dir() else f" ({entry.stat().st_size} bytes)" if entry.is_file() else ""
            lines.append(f"{prefix}{connector}{entry.name}{suffix}")
            if entry.is_dir():
                ext = "    " if is_last else "│   "
                _tree(entry, prefix + ext, depth + 1)

    _tree(base, "", 0)
    return "\n".join(lines)


# ============================================================
# 10. EDITAR NOTEBOOK (.ipynb)
# ============================================================
def editar_notebook(ruta_archivo: str, indice_celda: int, nuevo_contenido: str, tipo_celda: str = "code") -> str:
    """Edita una celda específica de un Jupyter notebook."""
    logger.info(f"Herramienta ejecutada: editar_notebook({ruta_archivo}, celda {indice_celda})")

    if not os.path.isabs(ruta_archivo):
        ruta_archivo = os.path.join(_shell_cwd or _get_base_dir(), ruta_archivo)

    try:
        with open(ruta_archivo, 'r', encoding='utf-8') as f:
            nb = json.load(f)

        cells = nb.get("cells", [])
        if indice_celda < 0 or indice_celda >= len(cells):
            return f"[ERROR] Índice {indice_celda} fuera de rango. El notebook tiene {len(cells)} celdas (0-{len(cells)-1})."

        # Actualizar celda
        cells[indice_celda]["source"] = nuevo_contenido.splitlines(True)
        if tipo_celda in ("code", "markdown", "raw"):
            cells[indice_celda]["cell_type"] = tipo_celda

        with open(ruta_archivo, 'w', encoding='utf-8') as f:
            json.dump(nb, f, indent=1, ensure_ascii=False)

        return f"[ÉXITO] Celda {indice_celda} de '{ruta_archivo}' actualizada."
    except json.JSONDecodeError:
        return f"[ERROR] '{ruta_archivo}' no es un JSON/notebook válido."
    except Exception as e:
        return f"[ERROR] Fallo al editar notebook: {str(e)}"


# ============================================================
# 11-14. TAREAS EN BACKGROUND
# ============================================================
def crear_tarea_fondo(comando: str, nombre: str = None, timeout: int = 300) -> str:
    """Crea una tarea ejecutándose en segundo plano."""
    cwd = _shell_cwd or _get_base_dir()
    
    blocked, reason = is_command_blocked(comando)
    if blocked:
        return f"[BLOQUEADO] {reason}"
    
    task = TASK_STORE.create_task(comando, cwd=cwd, name=nombre, timeout=timeout)
    return (
        f"[TAREA CREADA]\n"
        f"ID: {task.task_id}\n"
        f"Comando: {comando}\n"
        f"PID: {task.pid or 'iniciando...'}\n"
        f"Timeout: {timeout}s"
    )


def listar_tareas() -> str:
    """Lista todas las tareas en background."""
    tasks = TASK_STORE.list_tasks()
    if not tasks:
        return "No hay tareas en background."
    
    lines = [f"[{len(tasks)} TAREAS]"]
    for t in tasks:
        emoji = "🟢" if t.status == "running" else "✅" if t.status == "completed" else "❌"
        lines.append(f"{emoji} [{t.task_id}] {t.name} — {t.status} ({t.elapsed_seconds()}s)")
    return "\n".join(lines)


def ver_tarea(task_id: str, ultimas_lineas: int = 50) -> str:
    """Ver el output de una tarea en background."""
    task = TASK_STORE.get_task(task_id)
    if not task:
        return f"[ERROR] Tarea '{task_id}' no encontrada."
    return f"{task.get_summary()}\n\n[OUTPUT (últimas {ultimas_lineas} líneas)]\n{task.get_output(ultimas_lineas)}"


def parar_tarea(task_id: str) -> str:
    """Detiene una tarea en background."""
    if TASK_STORE.stop_task(task_id):
        return f"[ÉXITO] Tarea '{task_id}' detenida."
    return f"[ERROR] No se pudo detener la tarea '{task_id}'. Puede que ya haya terminado."


# ============================================================
# 15. TODO LIST
# ============================================================
def escribir_todos(accion: str = "listar", texto: str = "", indice: int = -1) -> str:
    """
    Lista de TODOs persistente para la sesión.
    Acciones: listar, agregar, completar, eliminar
    """
    global _todo_list

    if accion == "agregar" and texto:
        _todo_list.append({"texto": texto, "completado": False})
        return f"[TODO] Agregado: {texto} (#{len(_todo_list)})"
    
    elif accion == "completar" and 0 < indice <= len(_todo_list):
        _todo_list[indice - 1]["completado"] = True
        return f"[TODO] Marcado como completado: #{indice}"
    
    elif accion == "eliminar" and 0 < indice <= len(_todo_list):
        removed = _todo_list.pop(indice - 1)
        return f"[TODO] Eliminado: {removed['texto']}"
    
    # Listar
    if not _todo_list:
        return "No hay TODOs registrados."
    
    lines = [f"[TODO LIST ({len(_todo_list)} items)]"]
    for i, item in enumerate(_todo_list, 1):
        check = "✅" if item["completado"] else "⬜"
        lines.append(f"  {check} {i}. {item['texto']}")
    return "\n".join(lines)


# ============================================================
# 16. BUSCAR HERRAMIENTAS
# ============================================================
def buscar_herramientas(consulta: str = "") -> str:
    """Busca herramientas disponibles por nombre o descripción."""
    query = consulta.lower()
    results = []
    for tool in AGENT_TOOLS:
        name = tool["function"]["name"]
        desc = tool["function"]["description"]
        if not query or query in name.lower() or query in desc.lower():
            results.append(f"🔧 {name}: {desc[:100]}...")
    
    if not results:
        return f"No se encontraron herramientas que coincidan con '{consulta}'."
    return f"[{len(results)} herramientas encontradas]\n" + "\n".join(results)


# ============================================================
# 17. COORDINAR SUBAGENTES (Multi-agente mejorado)
# ============================================================
def coordinar_subagentes(tareas: list, contexto_compartido: str = "") -> str:
    """
    Sistema de Multi-agente con workers paralelos.
    Cada worker es una instancia independiente del LLM que procesa una tarea.
    Versión mejorada del Coordinator de Claurst.
    """
    logger.info(f"Modo Coordinator Activado: {len(tareas)} sub-agentes despachados.")
    print(f"[Coordinator] Levantando {len(tareas)} workers paralelos...")
    from config.settings import LLM_MODEL, LLM_BASE_URL, LLM_API_KEY
    from openai import OpenAI

    _cliente = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)

    def _run_worker(idx, tarea):
        try:
            system = (
                "Eres un Worker de equipo. Eres extremadamente técnico, rápido y preciso. "
                "Regresas solo bloques limpios y resultados concretos según tu tarea asignada. "
                "No hagas introducciones ni disclaimers."
            )
            if contexto_compartido:
                system += f"\n\n[CONTEXTO COMPARTIDO]\n{contexto_compartido}"

            res = _cliente.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": tarea}
                ],
                temperature=0.5,
                max_tokens=3000,
            )
            return res.choices[0].message.content.strip()
        except Exception as e:
            return f"Error en worker: {e}"

    resultados = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(len(tareas), 10)) as exc:
        futuros = {exc.submit(_run_worker, i, t): (i, t) for i, t in enumerate(tareas)}
        for futuro in concurrent.futures.as_completed(futuros):
            idx, tarea_original = futuros[futuro]
            resultado = futuro.result()
            resultados.append(f"### Worker [{idx+1}] — {tarea_original[:50]}... ###\n{resultado}\n")

    print("[Coordinator] Síntesis consolidada exitosamente.")
    return "\n".join(resultados)


# ============================================================
# 18. DORMIR (pausa deliberada)
# ============================================================
def dormir(segundos: int = 5, motivo: str = "") -> str:
    """Pausa deliberada entre operaciones. Útil para esperar resultados."""
    seconds = min(segundos, 60)  # Máximo 60 segundos
    msg = f"Durmiendo {seconds}s"
    if motivo:
        msg += f" ({motivo})"
    print(f"[Sleep] {msg}")
    time.sleep(seconds)
    return f"[ÉXITO] {msg} — completado."


# ============================================================
# 19. INFO PROYECTO (Context Analyzer)
# ============================================================
def info_proyecto(ruta: str = None) -> str:
    """Analiza el contexto de un proyecto de programación."""
    target = ruta or (_shell_cwd or _get_base_dir())
    if not os.path.isabs(target):
        target = os.path.join(_shell_cwd or _get_base_dir(), target)
    return analizar_proyecto(target)


# ============================================================
# 20. CONTROLAR UI (Automatización de ratón/teclado)
# ============================================================
def controlar_ui(teclas: list = None, escribir: str = None, click_x: int = None, click_y: int = None, click: bool = False, pausa: int = 1) -> str:
    """Controla el ratón y el teclado de la computadora."""
    try:
        import pyautogui
        import keyboard
    except ImportError:
        return "[ERROR] Librerías de UI no instaladas. Ejecuta pip install pyautogui keyboard primero."

    logger.info("Herramienta ejecutada: controlar_ui")
    res = []
    try:
        if click_x is not None and click_y is not None:
            pyautogui.click(click_x, click_y)
            res.append(f"Click en ({click_x}, {click_y})")
        elif click:
            pyautogui.click()
            res.append("Click en posición actual")

        if escribir:
            # Escribir con un pequeño intervalo para parecer natural
            pyautogui.write(escribir, interval=0.05)
            res.append(f"Texto escrito: '{escribir}'")

        if teclas:
            for tecla in teclas:
                pyautogui.press(tecla)
                time.sleep(0.5)
            res.append(f"Teclas presionadas: {teclas}")

        if pausa > 0:
            time.sleep(pausa)
            res.append(f"Pausa de {pausa}s")

        return "[ÉXITO] Acciones de UI completadas:\n- " + "\n- ".join(res)
    except Exception as e:
        return f"[ERROR] Fallo al controlar UI: {e}"


# ============================================================
# 21. EJECUTAR PYTHON LOCAL
# ============================================================
def ejecutar_python_local(codigo: str) -> str:
    """Ejecuta código python en caliente en el mismo entorno."""
    logger.info("Herramienta ejecutada: ejecutar_python_local")
    import ast
    import sys
    from io import StringIO
    
    blocked_keywords = ["os.system", "subprocess.call", "rm -rf"]
    for kw in blocked_keywords:
        if kw in codigo:
            return f"[ERROR] Palabra clave bloqueada en código Python: {kw}"

    old_stdout = sys.stdout
    old_stderr = sys.stderr
    redirected_output = StringIO()
    redirected_error = StringIO()
    sys.stdout = redirected_output
    sys.stderr = redirected_error

    try:
        # Parse para validación rápida
        ast.parse(codigo)
        # Ejecutar en el global space
        exec(codigo, globals())
        out = redirected_output.getvalue()
        err = redirected_error.getvalue()
        res = ""
        if out: res += f"[SALIDA]\n{out}\n"
        if err: res += f"[ERRORES]\n{err}\n"
        if not res: res = "[ÉXITO] Ejecutado sin salida."
        return res
    except Exception as e:
        err = redirected_error.getvalue()
        return f"[ERROR] Excepción: {e}\n[TRACE]\n{err}"
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr


# ============================================================
# HABILIDADES (SKILLS) - ANTIGRAVITY
# ============================================================
def buscar_skill(consulta: str) -> str:
    """Busca habilidades en skills_index.json."""
    logger.info(f"Herramienta ejecutada: buscar_skill('{consulta}')")
    import os, json
    
    index_path = os.path.join(WORKING_DIRECTORY, "skills_index.json")
    if not os.path.exists(index_path):
        return "El archivo de índice skills_index.json no se encuentra en la base del proyecto Cortana."
        
    try:
        with open(index_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        consulta_lower = consulta.lower()
        resultados = []
        
        if isinstance(data, list):
            for skill in data:
                nombre = skill.get("skill", "")
                desc = skill.get("description", "")
                cats = str(skill.get("categories", []))
                
                if consulta_lower in nombre.lower() or consulta_lower in desc.lower() or consulta_lower in cats.lower():
                    resultados.append(f"- {nombre}: {desc}")
        elif isinstance(data, dict):
            for key, val in data.items():
                if isinstance(val, dict):
                    desc = val.get("description", "")
                else:
                    desc = str(val)
                if consulta_lower in key.lower() or consulta_lower in desc.lower():
                    resultados.append(f"- {key}: {desc}")
                    
        if not resultados:
            skills_dir = os.path.join(WORKING_DIRECTORY, "skills")
            if os.path.isdir(skills_dir):
                carpetas = [d for d in os.listdir(skills_dir) if os.path.isdir(os.path.join(skills_dir, d))]
                for carpeta in carpetas:
                    if consulta_lower in carpeta.lower():
                        resultados.append(f"- {carpeta} (Encontrado por búsqueda de carpeta directa)")
                        
        if not resultados:
            return f"No se encontraron skills relacionadas con '{consulta}'. Intenta otros términos o en inglés."
            
        if len(resultados) > 30:
            return "Se encontraron demasiados resultados:\\n" + "\\n".join(resultados[:30]) + "\\n(...hay más)"
        return "Skills encontradas:\\n" + "\\n".join(resultados)
    except Exception as e:
        return f"Error al buscar skills: {e}"

def leer_skill(nombre_skill: str) -> str:
    """Lee y devuelve el archivo SKILL.md."""
    logger.info(f"Herramienta ejecutada: leer_skill('{nombre_skill}')")
    import os
    
    nombre_skill = nombre_skill.strip().replace(" ", "-").lower()
    if nombre_skill.startswith("@"):
        nombre_skill = nombre_skill[1:]
        
    ruta_skill = os.path.join(WORKING_DIRECTORY, "skills", nombre_skill, "SKILL.md")
    if not os.path.exists(ruta_skill):
        ruta_readme = os.path.join(WORKING_DIRECTORY, "skills", nombre_skill, "README.md")
        if os.path.exists(ruta_readme):
            ruta_skill = ruta_readme
        else:
            return f"No se encontró la instrucción SKILL.md para '{nombre_skill}'. Verifica el nombre con buscar_skill."
            
    try:
        with open(ruta_skill, "r", encoding="utf-8") as f:
            contenido = f.read()
        return f"--- CONTENIDO DE LA SKILL '{nombre_skill}' ---\\n{contenido}\\n--- FIN DE LA SKILL ---"
    except Exception as e:
        return f"Error leyendo la skill: {str(e)}"

# ============================================================
# DEFINICIONES JSON SCHEMA PARA EL LLM (Function Calling)
# ============================================================

AGENT_TOOLS = [
    # 1. Shell
    {
        "type": "function",
        "function": {
            "name": "ejecutar_shell",
            "description": "Ejecuta un comando en la terminal del sistema (bash/zsh en Mac/Linux, PowerShell en Windows). El directorio de trabajo persiste entre comandos. Úsalo para correr scripts, instalar dependencias, comandos git, compilar, etc. Los comandos peligrosos (rm -rf /, format C:) son bloqueados automáticamente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comando": {"type": "string", "description": "El comando a ejecutar"},
                    "timeout": {"type": "integer", "description": "Timeout en segundos (default: 120, max: 600)"},
                    "descripcion": {"type": "string", "description": "Descripción breve de qué hace este comando"},
                    "en_background": {"type": "boolean", "description": "True para ejecutar en segundo plano"}
                },
                "required": ["comando"],
            },
        },
    },
    # 2. Leer archivo
    {
        "type": "function",
        "function": {
            "name": "leer_archivo",
            "description": "Lee el contenido de un archivo. Puedes especificar un rango de líneas para leer solo una parte. Usa esto SIEMPRE antes de editar un archivo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta_archivo": {"type": "string", "description": "Ruta del archivo a leer"},
                    "linea_inicio": {"type": "integer", "description": "Línea de inicio (1-indexed, opcional)"},
                    "linea_fin": {"type": "integer", "description": "Línea final (1-indexed, opcional)"}
                },
                "required": ["ruta_archivo"],
            },
        },
    },
    # 3. Escribir archivo
    {
        "type": "function",
        "function": {
            "name": "escribir_archivo",
            "description": "Crea un archivo nuevo o sobrescribe uno existente con contenido completo. Usa esto para crear archivos nuevos. Para editar archivos existentes, usa editar_archivo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta_archivo": {"type": "string", "description": "Ruta del archivo a crear/sobrescribir"},
                    "contenido": {"type": "string", "description": "Contenido completo del archivo"}
                },
                "required": ["ruta_archivo", "contenido"],
            },
        },
    },
    # 4. Editar archivo
    {
        "type": "function",
        "function": {
            "name": "editar_archivo",
            "description": "Edición quirúrgica: reemplaza un string exacto por otro dentro de un archivo. El texto_viejo DEBE coincidir exactamente (incluyendo indentación y espacios). SIEMPRE lee el archivo primero antes de editarlo. Para ediciones grandes, usa escribir_archivo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta_archivo": {"type": "string", "description": "Ruta del archivo a editar"},
                    "texto_viejo": {"type": "string", "description": "Texto exacto a reemplazar (debe ser único en el archivo)"},
                    "texto_nuevo": {"type": "string", "description": "Texto nuevo que reemplazará al viejo"},
                    "reemplazar_todo": {"type": "boolean", "description": "True para reemplazar TODAS las ocurrencias"}
                },
                "required": ["ruta_archivo", "texto_viejo", "texto_nuevo"],
            },
        },
    },
    # 5. Buscar grep
    {
        "type": "function",
        "function": {
            "name": "buscar_grep",
            "description": "Búsqueda con regex en archivos de forma recursiva (como ripgrep/grep). Busca patrones dentro del contenido de archivos. Perfecto para encontrar definiciones de funciones, usos de variables, TODOs, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patron": {"type": "string", "description": "Patrón regex a buscar"},
                    "ruta": {"type": "string", "description": "Directorio o archivo donde buscar (default: directorio actual)"},
                    "tipo_archivo": {"type": "string", "description": "Filtrar por tipo: py, js, ts, rs, html, css, json, etc."},
                    "modo": {"type": "string", "description": "'contenido' (default), 'archivos' (solo nombres), o 'conteo'"},
                    "contexto": {"type": "integer", "description": "Líneas de contexto alrededor de cada match"},
                    "case_insensitive": {"type": "boolean", "description": "Ignorar mayúsculas/minúsculas"},
                    "limite": {"type": "integer", "description": "Máximo de resultados (default: 50)"}
                },
                "required": ["patron"],
            },
        },
    },
    # 6. Buscar glob
    {
        "type": "function",
        "function": {
            "name": "buscar_glob",
            "description": "Busca archivos por nombre/patrón glob de forma recursiva. Usa ** para recursividad. Ejemplos: '**/*.py' (todos los .py), '**/test_*' (archivos de test), '**/*.{js,ts}'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "patron": {"type": "string", "description": "Patrón glob (ej: '**/*.py', 'src/**/*.js')"},
                    "ruta": {"type": "string", "description": "Directorio base (default: directorio actual)"}
                },
                "required": ["patron"],
            },
        },
    },
    # 7. Buscar web
    {
        "type": "function",
        "function": {
            "name": "buscar_web",
            "description": "Busca información en la web usando DuckDuckGo. Útil para documentación, ejemplos, noticias, o información que no está en tu entrenamiento.",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {"type": "string", "description": "La consulta de búsqueda"},
                    "num_resultados": {"type": "integer", "description": "Número de resultados (default: 5, max: 10)"}
                },
                "required": ["consulta"],
            },
        },
    },
    # 8. Descargar URL
    {
        "type": "function",
        "function": {
            "name": "descargar_url",
            "description": "Descarga el contenido de una URL y lo convierte a texto plano. Ideal para leer documentación, APIs, páginas web. El HTML se convierte automáticamente a texto.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL a descargar"},
                    "max_chars": {"type": "integer", "description": "Máximo de caracteres a retornar (default: 20000)"}
                },
                "required": ["url"],
            },
        },
    },
    # 9. Listar directorio
    {
        "type": "function",
        "function": {
            "name": "listar_directorio",
            "description": "Lista el contenido de un directorio en forma de árbol, mostrando archivos y subdirectorios con sus tamaños.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Directorio a listar (default: directorio actual)"},
                    "profundidad": {"type": "integer", "description": "Niveles de profundidad (default: 2)"}
                },
                "required": [],
            },
        },
    },
    # 10. Editar notebook
    {
        "type": "function",
        "function": {
            "name": "editar_notebook",
            "description": "Edita una celda de un Jupyter notebook (.ipynb). Especifica el índice de la celda (0-based) y el nuevo contenido.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta_archivo": {"type": "string", "description": "Ruta del archivo .ipynb"},
                    "indice_celda": {"type": "integer", "description": "Índice de la celda a editar (0-based)"},
                    "nuevo_contenido": {"type": "string", "description": "Nuevo contenido de la celda"},
                    "tipo_celda": {"type": "string", "description": "'code', 'markdown', o 'raw' (default: 'code')"}
                },
                "required": ["ruta_archivo", "indice_celda", "nuevo_contenido"],
            },
        },
    },
    # 11. Crear tarea en background
    {
        "type": "function",
        "function": {
            "name": "crear_tarea_fondo",
            "description": "Lanza un comando en segundo plano sin bloquear la conversación. Perfecto para servidores, compilaciones largas, tests, etc. Usa listar_tareas y ver_tarea para monitorear.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comando": {"type": "string", "description": "Comando a ejecutar en background"},
                    "nombre": {"type": "string", "description": "Nombre descriptivo de la tarea"},
                    "timeout": {"type": "integer", "description": "Timeout en segundos (default: 300)"}
                },
                "required": ["comando"],
            },
        },
    },
    # 12. Listar tareas
    {
        "type": "function",
        "function": {
            "name": "listar_tareas",
            "description": "Muestra todas las tareas ejecutándose en background con su estado actual.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    # 13. Ver tarea
    {
        "type": "function",
        "function": {
            "name": "ver_tarea",
            "description": "Muestra el output y estado detallado de una tarea en background específica.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "ID de la tarea"},
                    "ultimas_lineas": {"type": "integer", "description": "Cantidad de líneas a mostrar (default: 50)"}
                },
                "required": ["task_id"],
            },
        },
    },
    # 14. Parar tarea
    {
        "type": "function",
        "function": {
            "name": "parar_tarea",
            "description": "Detiene una tarea ejecutándose en background.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "ID de la tarea a detener"}
                },
                "required": ["task_id"],
            },
        },
    },
    # 15. TODO list
    {
        "type": "function",
        "function": {
            "name": "escribir_todos",
            "description": "Gestión de lista de tareas TODO durante la sesión. Acciones: 'listar', 'agregar', 'completar', 'eliminar'.",
            "parameters": {
                "type": "object",
                "properties": {
                    "accion": {"type": "string", "description": "'listar', 'agregar', 'completar', o 'eliminar'"},
                    "texto": {"type": "string", "description": "Texto del TODO (para 'agregar')"},
                    "indice": {"type": "integer", "description": "Número del TODO (para 'completar' o 'eliminar')"}
                },
                "required": [],
            },
        },
    },
    # 16. Buscar herramientas
    {
        "type": "function",
        "function": {
            "name": "buscar_herramientas",
            "description": "Busca herramientas disponibles por nombre o descripción. Útil cuando no estás seguro de qué herramienta usar.",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {"type": "string", "description": "Término de búsqueda (vacío = listar todas)"}
                },
                "required": [],
            },
        },
    },
    # 17. Coordinar subagentes
    {
        "type": "function",
        "function": {
            "name": "coordinar_subagentes",
            "description": "Modo Multi-Agente: lanza múltiples IA Workers en paralelo para resolver tareas independientes simultáneamente. Cada worker es una instancia separada del LLM. Los workers NO tienen acceso a herramientas — dales toda la información necesaria en la descripción de la tarea.",
            "parameters": {
                "type": "object",
                "properties": {
                    "tareas": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Lista de tareas para los workers paralelos"
                    },
                    "contexto_compartido": {"type": "string", "description": "Contexto extra que se inyecta a todos los workers"}
                },
                "required": ["tareas"],
            },
        },
    },
    # 18. Dormir
    {
        "type": "function",
        "function": {
            "name": "dormir",
            "description": "Pausa deliberada. Útil cuando necesitas esperar antes de verificar algo (ej: esperar que un servidor arranque).",
            "parameters": {
                "type": "object",
                "properties": {
                    "segundos": {"type": "integer", "description": "Segundos a dormir (max: 60)"},
                    "motivo": {"type": "string", "description": "Por qué la pausa"}
                },
                "required": ["segundos"],
            },
        },
    },
    # 19. Info proyecto
    {
        "type": "function",
        "function": {
            "name": "info_proyecto",
            "description": "Analiza un directorio de proyecto y devuelve: estructura de archivos, lenguajes detectados, info de git, archivos de configuración, y más. Úsalo al inicio de una sesión de programación para entender el contexto.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta del proyecto a analizar (default: directorio actual)"}
                },
                "required": [],
            },
        },
    },
    # 20. Controlar UI
    {
        "type": "function",
        "function": {
            "name": "controlar_ui",
            "description": "Controla el ratón y el teclado de la computadora. Úsalo para abrir aplicaciones, interactuar con ellas, presionar botones o escribir texto ciegamente. Las acciones se ejecutan en secuencia: click -> escribir -> teclas -> pausa.",
            "parameters": {
                "type": "object",
                "properties": {
                    "teclas": {"type": "array", "items": {"type": "string"}, "description": "Lista de teclas a presionar (e.g., ['tab', 'enter', 'win', 'ctrl'])\n"},
                    "escribir": {"type": "string", "description": "Texto a tipear en el teclado simulating typing natural."},
                    "click": {"type": "boolean", "description": "Si es true, hace click en la posición actual del ratón."},
                    "click_x": {"type": "integer", "description": "Posición X para hacer click (opcional)"},
                    "click_y": {"type": "integer", "description": "Posición Y para hacer click (opcional)"},
                    "pausa": {"type": "integer", "description": "Segundos a esperar después de las operaciones (default: 1)"}
                },
                "required": [],
            },
        },
    },
    # 21. Ejecutar Python Local
    {
        "type": "function",
        "function": {
            "name": "ejecutar_python_local",
            "description": "Ejecuta un script de Python de forma local y dinámica en el mismo proceso de Cortana. Te permite automatizar tareas sumamente avanzadas usando Playwright (web scraping / automatización de navegadores ciegamente), calculos avanzados, o control de sistema y procesos usando librerías nativas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "codigo": {"type": "string", "description": "El bloque de código Python a ejecutar"}
                },
                "required": ["codigo"],
            },
        },
    },
    # 22. Buscar Skill
    {
        "type": "function",
        "function": {
            "name": "buscar_skill",
            "description": "Busca dentro del inmenso catálogo de habilidades y directrices (más de 1300 best-practices, auditorías, automatizaciones). Úsalo cuando necesites saber cómo hacer un análisis o implementar un pipeline.",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {"type": "string", "description": "Término a buscar (ej. 'seo', 'react', 'security')"}
                },
                "required": ["consulta"],
            },
        },
    },
    # 23. Leer Skill
    {
        "type": "function",
        "function": {
            "name": "leer_skill",
            "description": "Carga en tu memoria las reglas e instrucciones específicas de una habilidad encontrada con buscar_skill. Siempre lee la skill antes de operar en algo importante.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre_skill": {"type": "string", "description": "El nombre exacto de la carpeta de la skill (ej. 'seo-audit')"}
                },
                "required": ["nombre_skill"],
            },
        },
    },
]


# ---- DICCIONARIO DE FUNCIONES EJECUTABLES ----
HERRAMIENTAS_EJECUTABLES = {
    "ejecutar_shell": ejecutar_shell,
    "leer_archivo": leer_archivo,
    "escribir_archivo": escribir_archivo,
    "editar_archivo": editar_archivo,
    "buscar_grep": buscar_grep,
    "buscar_glob": buscar_glob,
    "buscar_web": buscar_web,
    "descargar_url": descargar_url,
    "listar_directorio": listar_directorio,
    "editar_notebook": editar_notebook,
    "crear_tarea_fondo": crear_tarea_fondo,
    "listar_tareas": listar_tareas,
    "ver_tarea": ver_tarea,
    "parar_tarea": parar_tarea,
    "escribir_todos": escribir_todos,
    "buscar_herramientas": buscar_herramientas,
    "coordinar_subagentes": coordinar_subagentes,
    "dormir": dormir,
    "info_proyecto": info_proyecto,
    "controlar_ui": controlar_ui,
    "ejecutar_python_local": ejecutar_python_local,
    "buscar_skill": buscar_skill,
    "leer_skill": leer_skill,
}
