# ============================================================
# CORTANA JARVIS - modules/context_analyzer.py
# Analizador de Contexto de Proyecto
# Porteado del sistema ContextAnalyzer / claudemd de Claurst
# ============================================================

import os
import subprocess
import platform
import logging
from pathlib import Path
from collections import Counter

logger = logging.getLogger("cortana.context_analyzer")

# ---- EXTENSIONES POR LENGUAJE ----
LANGUAGE_MAP = {
    ".py": "Python", ".pyi": "Python",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".rs": "Rust",
    ".go": "Go",
    ".java": "Java",
    ".c": "C", ".h": "C",
    ".cpp": "C++", ".hpp": "C++", ".cc": "C++",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin",
    ".cs": "C#",
    ".html": "HTML", ".htm": "HTML",
    ".css": "CSS", ".scss": "CSS", ".sass": "CSS",
    ".json": "JSON",
    ".yaml": "YAML", ".yml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    ".md": "Markdown",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell",
    ".bat": "Batch", ".ps1": "PowerShell",
    ".sql": "SQL",
    ".r": "R",
    ".lua": "Lua",
    ".dart": "Dart",
}

# ---- ARCHIVOS DE CONFIGURACIÓN IMPORTANTES ----
CONFIG_FILES = [
    "package.json", "requirements.txt", "Pipfile", "setup.py", "pyproject.toml",
    "Cargo.toml", "go.mod", "pom.xml", "build.gradle",
    "Makefile", "CMakeLists.txt", "Dockerfile", "docker-compose.yml",
    ".env", ".gitignore", "README.md", "LEEME.md",
    "tsconfig.json", "vite.config.js", "webpack.config.js",
    ".eslintrc.json", ".prettier.json",
]

# ---- DIRECTORIOS A IGNORAR ----
IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "env",
    "target", "build", "dist", ".next", ".nuxt", "out",
    ".idea", ".vscode", ".vs", "vendor", "Pods",
    "temp_jarvis", "temp_claurst", "temp_claurst_repo",
    "audio", "logs", ".git",
}


def analizar_proyecto(directorio: str) -> str:
    """
    Analiza un directorio de proyecto y genera un contexto resumido
    para inyectar en el system prompt del LLM.
    
    Incluye:
    - Estructura del directorio (primeros 3 niveles)
    - Lenguajes detectados
    - Archivos de configuración encontrados
    - Info de Git (branch, último commit)
    - Contenido resumido de README
    - Info del sistema operativo
    
    Returns:
        String con el contexto del proyecto
    """
    ruta = Path(directorio)
    if not ruta.exists():
        return f"[Directorio '{directorio}' no encontrado]"

    secciones = []

    # 1. Info del sistema
    secciones.append(_info_sistema())

    # 2. Estructura del directorio
    secciones.append(_estructura_directorio(ruta))

    # 3. Lenguajes detectados
    secciones.append(_detectar_lenguajes(ruta))

    # 4. Archivos de configuración
    secciones.append(_archivos_config(ruta))

    # 5. Info de Git
    git_info = _info_git(directorio)
    if git_info:
        secciones.append(git_info)

    # 6. README resumido
    readme = _leer_readme(ruta)
    if readme:
        secciones.append(readme)

    contexto = "\n".join(filter(None, secciones))
    logger.info(f"Contexto de proyecto analizado: {len(contexto)} caracteres")
    return contexto


def _info_sistema() -> str:
    """Info del sistema operativo y entorno."""
    sistema = platform.system()
    release = platform.release()
    machine = platform.machine()
    python_ver = platform.python_version()

    shell = "zsh" if sistema == "Darwin" else "bash" if sistema != "Windows" else "PowerShell"

    return (
        f"[SISTEMA OPERATIVO]\n"
        f"OS: {sistema} {release} ({machine})\n"
        f"Python: {python_ver}\n"
        f"Shell: {shell}\n"
        f"Home: {Path.home()}"
    )


def _estructura_directorio(ruta: Path, max_depth: int = 3) -> str:
    """Genera un árbol del directorio hasta max_depth niveles."""
    lines = [f"[ESTRUCTURA DEL PROYECTO: {ruta.name}/]"]
    _tree(ruta, "", lines, max_depth, 0, max_items=50)
    return "\n".join(lines)


def _tree(ruta: Path, prefix: str, lines: list, max_depth: int, depth: int, max_items: int):
    """Construye un árbol de directorios recursivo."""
    if depth >= max_depth or len(lines) >= max_items:
        return

    try:
        entries = sorted(ruta.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower()))
    except PermissionError:
        return

    # Filtrar directorios ignorados
    entries = [e for e in entries if e.name not in IGNORE_DIRS and not e.name.startswith('.')]

    for i, entry in enumerate(entries):
        if len(lines) >= max_items:
            lines.append(f"{prefix}... ({len(entries) - i} más)")
            break

        is_last = i == len(entries) - 1
        connector = "└── " if is_last else "├── "
        suffix = "/" if entry.is_dir() else ""

        lines.append(f"{prefix}{connector}{entry.name}{suffix}")

        if entry.is_dir():
            extension = "    " if is_last else "│   "
            _tree(entry, prefix + extension, lines, max_depth, depth + 1, max_items)


def _detectar_lenguajes(ruta: Path) -> str:
    """Detecta lenguajes de programación por extensión de archivos."""
    counter = Counter()

    for root, dirs, files in os.walk(ruta):
        # Filtrar directorios ignorados
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith('.')]
        for f in files:
            ext = Path(f).suffix.lower()
            if ext in LANGUAGE_MAP:
                counter[LANGUAGE_MAP[ext]] += 1

    if not counter:
        return ""

    top = counter.most_common(8)
    langs = ", ".join([f"{lang} ({count})" for lang, count in top])
    return f"[LENGUAJES DETECTADOS]\n{langs}"


def _archivos_config(ruta: Path) -> str:
    """Lista archivos de configuración encontrados."""
    encontrados = []
    for cf in CONFIG_FILES:
        full = ruta / cf
        if full.exists():
            size = full.stat().st_size
            encontrados.append(f"  - {cf} ({size} bytes)")

    if not encontrados:
        return ""

    return "[ARCHIVOS DE CONFIGURACIÓN]\n" + "\n".join(encontrados)


def _info_git(directorio: str) -> str:
    """Extrae info de Git: branch, último commit, status."""
    try:
        # Verificar si es un repo git
        result = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=directorio, capture_output=True, text=True, timeout=5
        )
        if result.returncode != 0:
            return ""

        info = ["[GIT INFO]"]

        # Branch actual
        branch = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=directorio, capture_output=True, text=True, timeout=5
        ).stdout.strip()
        info.append(f"Branch: {branch or 'detached HEAD'}")

        # Último commit
        log = subprocess.run(
            ["git", "log", "-1", "--oneline"],
            cwd=directorio, capture_output=True, text=True, timeout=5
        ).stdout.strip()
        if log:
            info.append(f"Último commit: {log}")

        # Remote
        remote = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=directorio, capture_output=True, text=True, timeout=5
        ).stdout.strip()
        if remote:
            info.append(f"Remote: {remote}")

        # Archivos modificados
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=directorio, capture_output=True, text=True, timeout=5
        ).stdout.strip()
        if status:
            mod_count = len(status.splitlines())
            info.append(f"Archivos modificados: {mod_count}")

        return "\n".join(info)

    except Exception as e:
        logger.debug(f"Git info no disponible: {e}")
        return ""


def _leer_readme(ruta: Path) -> str:
    """Lee y extrae las primeras líneas del README."""
    for nombre in ["README.md", "LEEME.md", "readme.md", "README.txt"]:
        readme = ruta / nombre
        if readme.exists():
            try:
                with open(readme, 'r', encoding='utf-8') as f:
                    content = f.read(2000)  # Solo primeros 2000 chars
                # Tomar solo las primeras 20 líneas
                lines = content.splitlines()[:20]
                return f"[README ({nombre})]\n" + "\n".join(lines)
            except Exception:
                pass
    return ""
