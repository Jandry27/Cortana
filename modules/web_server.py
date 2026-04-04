# ============================================================
# CORTANA JARVIS - modules/web_server.py
# Servidor Web Flask — Interfaz Gráfica Futurista
# Conecta la GUI HTML con el cerebro de Cortana
# ============================================================

import os
import logging
import threading
from flask import Flask, request, jsonify, send_from_directory

logger = logging.getLogger("cortana.web")

# Ruta al directorio static/
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")

# Crear app Flask
app = Flask(__name__, static_folder=STATIC_DIR)

# Suprimir logs de Flask/Werkzeug para que no llene la consola
log_werkzeug = logging.getLogger('werkzeug')
log_werkzeug.setLevel(logging.ERROR)

# ---- Variables globales que se inyectan desde main.py ----
_pensar_func = None
_tools_log = []        # Lista de herramientas usadas en el último turno
_tools_lock = threading.Lock()


def set_brain_func(pensar):
    """Inyecta la función pensar() del brain.py."""
    global _pensar_func
    _pensar_func = pensar


# ============================================================
# RUTAS
# ============================================================

@app.route("/")
def index():
    """Sirve la interfaz gráfica futurista."""
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Endpoint principal de chat.
    Recibe: { "message": "texto del usuario" }
    Retorna: { "response": "texto de cortana", "tools_used": [...] }
    """
    global _tools_log

    if not _pensar_func:
        return jsonify({"error": "Cerebro no inicializado"}), 500

    data = request.get_json()
    if not data or "message" not in data:
        return jsonify({"error": "Mensaje vacío"}), 400

    mensaje = data["message"].strip()
    if not mensaje:
        return jsonify({"error": "Mensaje vacío"}), 400

    # Limpiar log de herramientas del turno anterior
    with _tools_lock:
        _tools_log = []

    # Interceptar los prints de herramientas para capturarlos
    import modules.agent as agent_module
    original_print = __builtins__.__dict__.get('print') if isinstance(__builtins__, dict) else getattr(__builtins__, 'print', print)
    
    tools_used = []
    
    # Monkey-patch para capturar las herramientas que se usan
    from modules.state import CortanaState
    _original_tool = CortanaState.current_tool
    
    class ToolTracker:
        """Rastrea herramientas usadas durante el turno."""
        _tracked = []
        
        @classmethod
        def track(cls, name):
            if name and name not in cls._tracked:
                cls._tracked.append(name)
        
        @classmethod
        def get_and_clear(cls):
            result = cls._tracked.copy()
            cls._tracked = []
            return result

    # Monitorear CortanaState.current_tool en un thread
    stop_tracking = threading.Event()
    
    def _track_tools():
        while not stop_tracking.is_set():
            tool = CortanaState.current_tool
            if tool:
                ToolTracker.track(tool)
            stop_tracking.wait(0.1)
    
    tracker_thread = threading.Thread(target=_track_tools, daemon=True)
    tracker_thread.start()

    try:
        # Llamar al cerebro de Cortana
        respuesta = _pensar_func(mensaje)
        
        # Detener tracking
        stop_tracking.set()
        tracker_thread.join(timeout=1)
        
        tools_used = ToolTracker.get_and_clear()

        return jsonify({
            "response": respuesta or "Sin respuesta.",
            "tools_used": tools_used,
        })

    except Exception as e:
        stop_tracking.set()
        logger.error(f"Error en /api/chat: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/status", methods=["GET"])
def status():
    """Estado actual de Cortana."""
    from modules.state import CortanaState
    return jsonify({
        "is_thinking": CortanaState.is_thinking,
        "current_tool": CortanaState.current_tool,
        "tool_cycle": CortanaState.tool_cycle,
        "total_tools_used": CortanaState.total_tools_used,
        "compact_count": CortanaState.compact_count,
        "estimated_tokens": CortanaState.estimated_tokens,
        "is_dreaming": CortanaState.is_dreaming,
    })


@app.route("/api/clear", methods=["POST"])
def clear():
    """Limpia el historial de conversación."""
    try:
        from modules.brain import limpiar_historial
        limpiar_historial()
        return jsonify({"status": "ok", "message": "Historial limpiado"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================
# ARRANQUE DEL SERVIDOR
# ============================================================

def arrancar_web(host="0.0.0.0", port=5000):
    """
    Arranca el servidor Flask.
    Se ejecuta en un hilo separado desde main.py.
    """
    logger.info(f"Servidor web arrancando en http://{host}:{port}")
    app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)
