# ============================================================
# CORTANA JARVIS - modules/jarvis_bridge.py
# Puente de Adaptación para Jarvis Engine (Terceros)
# ============================================================

import os
import sys
import logging

logger = logging.getLogger("cortana.jarvis")

# ---- Simulación de la API de Jarvis original ----
class MockJarvisAPI:
    """Emula la API `jarvis` que esperan los plugins originales para hablar o imprimir."""
    def __init__(self, voice_func):
        self.voice_func = voice_func

    def say(self, text, color=None):
        # Redirigir el "print" de Jarvis hacia la voz real de Cortana
        if text and str(text).strip():
            self.voice_func(str(text))
            print(f"[Jarvis-Plugin] {text}")

    def input(self, prompt="", color=None):
        # Si un plugin pide input interactivo (como la ciudad del clima)
        # por ahora frenamos y leemos la consola.
        print(f"[Jarvis-Plugin-Pregunta] {prompt}")
        return input("> ")
        
    def connection_error(self):
        self.voice_func("Hubo un error de red intentando conectar al servidor del plugin.")

class MockJarvisEngine:
    """Emula el núcleo de Jarvis para satisfacer las llamadas de `get_api()`"""
    def __init__(self, voice_func):
        self.api = MockJarvisAPI(voice_func)
    
    def get_api(self):
        return self.api
        
    def find_action(self, s, commands):
        if s in commands: return s
        for cmd in commands:
            if cmd in s: return cmd
        return "None"


class JarvisBridge:
    def __init__(self, voice_func):
        self.voice_func = voice_func
        self._plugins = {}
        self.jarvis_engine = MockJarvisEngine(voice_func)
        
    def _cargar_plugins(self):
        """Inyecta el path y usa el PluginManager oficial de la carpeta clonada."""
        base_dir = os.path.abspath("temp_jarvis")
        cli_dir = os.path.join(base_dir, "jarviscli")
        
        if not os.path.exists(cli_dir):
            logger.warning("No se encontró temp_jarvis. Se omite carga de Engine Jarvis.")
            return

        sys.path.insert(0, base_dir)
        sys.path.insert(0, cli_dir)
        
        try:
            from PluginManager import PluginManager
            # Instanciar el motor mágico de plugins del repo
            pm = PluginManager()
            pm.add_directory(os.path.join(cli_dir, "plugins"))
            self._plugins = pm.get_plugins()
        except Exception as e:
            logger.error(f"Fallo al cargar plugins de Jarvis: {e}")

    def listar_plugins(self):
        """Devuelve los nombres de todos los plugins detectados."""
        return list(self._plugins.keys())

    def ejecutar(self, plugin_name: str, args: str) -> tuple[bool, str]:
        """
        Ejecuta engañando al plugin con la interfaz simulada.
        """
        if plugin_name not in self._plugins:
            return False, f"El módulo {plugin_name} no está instalado o falló al cargar."
            
        plugin_instance = self._plugins[plugin_name]
        
        try:
            # Invocar `run(jarvis, s)`
            plugin_instance.run(self.jarvis_engine, args)
            return True, ""
        except Exception as e:
            return False, str(e)
