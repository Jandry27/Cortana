# ============================================================
# CORTANA JARVIS - modules/bash_classifier.py
# Clasificador de Seguridad para Comandos de Terminal
# Porteado del sistema BashRiskClassifier de Claurst
# ============================================================

import re
import logging
import platform

logger = logging.getLogger("cortana.bash_classifier")

# ---- NIVELES DE RIESGO ----
class RiskLevel:
    LOW = "low"           # ls, pwd, cat, echo — seguro siemrpe
    MEDIUM = "medium"     # pip install, npm install — requiere atención
    HIGH = "high"         # rm, chmod — potencialmente destructivo
    CRITICAL = "critical" # rm -rf /, fork bomb — BLOQUEADO SIEMPRE

# ---- PATRONES CRÍTICOS (NUNCA se ejecutan) ----
CRITICAL_PATTERNS = [
    # Borrado masivo
    r"rm\s+(-[rfRF]+\s+)?/\s*$",               # rm -rf /
    r"rm\s+(-[rfRF]+\s+)?/\*",                  # rm -rf /*  
    r"rm\s+-[rfRF]*\s+~/?$",                    # rm -rf ~/
    r"rm\s+-[rfRF]*\s+\$HOME/?$",               # rm -rf $HOME/
    # Fork bombs
    r":\(\)\{\s*:\|:&\s*\};:",                   # :(){ :|:& };:
    r"\.\/?\s*\|\s*\.\/?\s*&",                   # Fork bomb patterns
    # Destrucción de disco
    r"dd\s+if=.+\s+of=/dev/[sh]d",               # dd al disco
    r"mkfs\.\w+\s+/dev/[sh]d",                   # Formatear disco
    # Descarga y ejecución ciega
    r"curl.*\|\s*(ba)?sh",                        # curl | bash sin inspección
    r"wget.*\|\s*(ba)?sh",                        # wget | bash
    # Permisos peligrosos
    r"chmod\s+(-R\s+)?777\s+/",                   # chmod 777 / 
    r"chown\s+(-R\s+)?\S+\s+/\s*$",              # chown recursivo en /
    # Apagado/reinicio sin aviso (en modo agente deberían ser intencionales)
    # Windows
    r"format\s+[A-Z]:",                           # format C:
    r"del\s+/[sS]\s+/[qQ]\s+[A-Z]:\\",          # del /s /q C:\
    r"rd\s+/[sS]\s+/[qQ]\s+[A-Z]:\\",           # rd /s /q C:\
]

# ---- PATRONES DE RIESGO ALTO ----
HIGH_PATTERNS = [
    r"rm\s+",                          # Cualquier rm
    r"rmdir\s+",                       # rmdir
    r"chmod\s+",                       # chmod
    r"chown\s+",                       # chown 
    r"kill\s+-9",                      # kill -9
    r"killall\s+",                     # killall
    r"pkill\s+",                       # pkill
    r"sudo\s+",                        # sudo (elevación)
    r"su\s+",                          # switch user
    r"shutdown",                       # apagar
    r"reboot",                         # reiniciar
    r"systemctl\s+(stop|disable)",     # parar servicios
    # Windows
    r"del\s+",                         # Borrar archivo
    r"rmdir\s+",                       # Borrar directorio
    r"taskkill\s+",                    # Matar proceso
    r"net\s+(stop|user|localgroup)",   # Comandos de red/usuarios
    r"reg\s+(delete|add)",             # Editar registro
]

# ---- PATRONES DE RIESGO MEDIO ----
MEDIUM_PATTERNS = [
    r"pip\s+install",                  # Instalar paquetes Python
    r"pip3\s+install",
    r"npm\s+install",                  # Instalar paquetes Node
    r"yarn\s+add",
    r"brew\s+install",                 # Homebrew
    r"apt\s+(install|remove)",         # APT
    r"git\s+(push|commit|reset|rebase)",  # Git destructivo
    r"mv\s+",                          # Mover archivos
    r"cp\s+-[rR]",                     # Copiar recursivo
    r"wget\s+",                        # Descargas
    r"curl\s+.*-[oO]",                 # Descargas con curl
    r"docker\s+(rm|stop|kill)",        # Docker destructivo
    # Windows
    r"move\s+",                        # Mover archivos 
    r"copy\s+",                        # Copiar archivos
    r"xcopy\s+",                       # Copiar masivo
    r"robocopy\s+",                    # Copiar masivo
]

# ---- PATRONES SEGUROS (siempre LOW) ----
SAFE_PATTERNS = [
    r"^ls\b",  r"^dir\b",  r"^pwd\b",  r"^cd\b",
    r"^cat\b", r"^head\b", r"^tail\b", r"^less\b", r"^more\b",
    r"^echo\b", r"^printf\b", r"^print\b",
    r"^wc\b",  r"^sort\b", r"^uniq\b", r"^grep\b", r"^find\b",
    r"^which\b", r"^where\b", r"^type\b", r"^file\b",
    r"^date\b", r"^cal\b",  r"^uptime\b", r"^whoami\b", r"^hostname\b",
    r"^uname\b", r"^env\b",  r"^printenv\b", r"^set\b",
    r"^python3?\s+--version", r"^node\s+--version", r"^npm\s+--version",
    r"^git\s+(status|log|diff|branch|show|remote|fetch|pull)\b",
    r"^pip3?\s+(list|show|freeze)\b",
    r"^tree\b", r"^df\b", r"^du\b", r"^free\b", r"^top\b", r"^htop\b",
    r"^man\b", r"^help\b", r"^info\b",
    # Windows
    r"^Get-", r"^Write-", r"^Select-",
    r"^systeminfo\b", r"^ipconfig\b", r"^netstat\b",
]


def classify_bash_command(command: str) -> str:
    """
    Clasifica un comando de terminal por su nivel de riesgo.
    
    Returns:
        RiskLevel.LOW | RiskLevel.MEDIUM | RiskLevel.HIGH | RiskLevel.CRITICAL
    """
    cmd = command.strip()
    
    if not cmd:
        return RiskLevel.LOW
    
    # 1. Verificar patrones CRÍTICOS (NUNCA ejecutar)
    for pattern in CRITICAL_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            logger.warning(f"Comando CRÍTICO bloqueado: {cmd}")
            return RiskLevel.CRITICAL
    
    # 2. Verificar si es un comando SEGURO conocido
    for pattern in SAFE_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            return RiskLevel.LOW
    
    # 3. Verificar riesgo ALTO
    for pattern in HIGH_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            logger.info(f"Comando de riesgo ALTO detectado: {cmd}")
            return RiskLevel.HIGH
    
    # 4. Verificar riesgo MEDIO
    for pattern in MEDIUM_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            return RiskLevel.MEDIUM
    
    # 5. Por defecto: MEDIO (precaución para comandos desconocidos)
    return RiskLevel.MEDIUM


def is_command_blocked(command: str) -> tuple:
    """
    Verifica si un comando debe ser bloqueado.
    
    Returns:
        (blocked: bool, reason: str)
    """
    risk = classify_bash_command(command)
    if risk == RiskLevel.CRITICAL:
        return True, f"Comando bloqueado: clasificado como riesgo CRÍTICO por el sistema de seguridad. Comando: {command}"
    return False, ""


def get_shell_command() -> tuple:
    """
    Retorna el shell y flag apropiados para el sistema operativo actual.
    
    Returns:
        (shell: str, flag: str)
    """
    sistema = platform.system()
    if sistema == "Windows":
        return "powershell", "-Command"
    elif sistema == "Darwin":  # macOS
        return "zsh", "-c"
    else:  # Linux y otros
        return "bash", "-c"
