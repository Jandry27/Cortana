# ============================================================
# CORTANA JARVIS - modules/task_manager.py
# Gestor de Tareas en Background
# Porteado del sistema BackgroundTask/TaskStore de Claurst
# ============================================================

import subprocess
import threading
import time
import uuid
import platform
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict
from modules.bash_classifier import get_shell_command

logger = logging.getLogger("cortana.task_manager")


# ---- ESTADOS DE TAREA ----
class TaskStatus:
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BackgroundTask:
    """Representa una tarea ejecutándose en segundo plano."""
    task_id: str
    name: str
    command: str
    status: str = TaskStatus.RUNNING
    output_lines: list = field(default_factory=list)
    error_lines: list = field(default_factory=list)
    exit_code: Optional[int] = None
    pid: Optional[int] = None
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    process: Optional[subprocess.Popen] = None

    def elapsed_seconds(self) -> float:
        end = self.completed_at or time.time()
        return round(end - self.created_at, 2)

    def append_output(self, line: str):
        self.output_lines.append(line)
        # Limitar a las últimas 500 líneas para no saturar memoria
        if len(self.output_lines) > 500:
            self.output_lines = self.output_lines[-500:]

    def get_output(self, last_n: int = 50) -> str:
        lines = self.output_lines[-last_n:]
        return "\n".join(lines) if lines else "(sin output)"

    def get_summary(self) -> str:
        return (
            f"ID: {self.task_id}\n"
            f"Nombre: {self.name}\n"
            f"Estado: {self.status}\n"
            f"PID: {self.pid or 'N/A'}\n"
            f"Tiempo: {self.elapsed_seconds()}s\n"
            f"Líneas de output: {len(self.output_lines)}"
        )


class TaskStore:
    """
    Almacén global de tareas en background.
    Permite crear, listar, monitorear y detener tareas.
    """

    def __init__(self):
        self._tasks: Dict[str, BackgroundTask] = {}
        self._lock = threading.Lock()

    def create_task(self, command: str, cwd: str, name: str = None, timeout: int = 300) -> BackgroundTask:
        """
        Crea y lanza una tarea en background.
        
        Args:
            command: Comando a ejecutar
            cwd: Directorio de trabajo
            name: Nombre descriptivo (default: los primeros 60 chars del comando)
            timeout: Timeout en segundos (default: 300s = 5 min)
        
        Returns:
            BackgroundTask creada
        """
        task_id = str(uuid.uuid4())[:8]
        task_name = name or command[:60]

        task = BackgroundTask(
            task_id=task_id,
            name=task_name,
            command=command,
        )

        shell, flag = get_shell_command()

        def _run():
            try:
                proc = subprocess.Popen(
                    [shell, flag, command],
                    cwd=cwd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    stdin=subprocess.DEVNULL,
                    text=True,
                    bufsize=1,
                )
                task.process = proc
                task.pid = proc.pid

                # Leer stdout en un hilo
                def _read_stdout():
                    for line in proc.stdout:
                        task.append_output(line.rstrip('\n'))

                # Leer stderr en un hilo
                def _read_stderr():
                    for line in proc.stderr:
                        task.error_lines.append(line.rstrip('\n'))
                        task.append_output(f"STDERR: {line.rstrip()}")

                t_out = threading.Thread(target=_read_stdout, daemon=True)
                t_err = threading.Thread(target=_read_stderr, daemon=True)
                t_out.start()
                t_err.start()

                # Esperar con timeout
                try:
                    proc.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    task.status = TaskStatus.FAILED
                    task.append_output(f"[TIMEOUT] La tarea excedió {timeout}s y fue terminada.")
                    task.completed_at = time.time()
                    return

                t_out.join(timeout=5)
                t_err.join(timeout=5)

                task.exit_code = proc.returncode
                task.completed_at = time.time()

                if proc.returncode == 0:
                    task.status = TaskStatus.COMPLETED
                else:
                    task.status = TaskStatus.FAILED
                    task.append_output(f"[EXIT CODE: {proc.returncode}]")

            except Exception as e:
                task.status = TaskStatus.FAILED
                task.append_output(f"[ERROR] {str(e)}")
                task.completed_at = time.time()
                logger.error(f"Error en tarea {task_id}: {e}")

        # Lanzar en hilo daemon
        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

        with self._lock:
            self._tasks[task_id] = task

        logger.info(f"Tarea background creada: {task_id} — {task_name}")
        return task

    def get_task(self, task_id: str) -> Optional[BackgroundTask]:
        with self._lock:
            return self._tasks.get(task_id)

    def list_tasks(self) -> list:
        with self._lock:
            return list(self._tasks.values())

    def stop_task(self, task_id: str) -> bool:
        with self._lock:
            task = self._tasks.get(task_id)
        if not task:
            return False
        if task.process and task.status == TaskStatus.RUNNING:
            try:
                task.process.kill()
                task.status = TaskStatus.CANCELLED
                task.completed_at = time.time()
                task.append_output("[CANCELADO] Tarea terminada por el usuario.")
                return True
            except Exception as e:
                logger.error(f"Error deteniendo tarea {task_id}: {e}")
        return False

    def cleanup_old(self, max_age_seconds: int = 3600):
        """Elimina tareas completadas más viejas que max_age_seconds."""
        now = time.time()
        with self._lock:
            to_remove = []
            for tid, task in self._tasks.items():
                if task.status != TaskStatus.RUNNING and task.completed_at:
                    if now - task.completed_at > max_age_seconds:
                        to_remove.append(tid)
            for tid in to_remove:
                del self._tasks[tid]


# ---- INSTANCIA GLOBAL ----
TASK_STORE = TaskStore()
