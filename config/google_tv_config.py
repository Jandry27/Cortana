#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuración para Google TV/Chromecast
"""

# Configuración predeterminada para Google TV
GOOGLE_TV_CONFIG = {
    # Nombre del dispositivo (se detecta automáticamente con 'googletv scan')
    "default_device": None,
    
    # Volumen predeterminado (1-100)
    "default_volume": 50,
    
    # Tiempo de espera para conexión (segundos)
    "connection_timeout": 10,
    
    # Intentar reconectar automáticamente
    "auto_reconnect": True,
    
    # Comandos de voz predefinidos
    "voice_commands": {
        "enciende la tele": "googletv connect",
        "apaga la tele": "googletv stop",
        "sube volumen": "googletv volume +10",
        "baja volumen": "googletv volume -10",
        "pausa": "googletv pause",
        "continúa": "googletv resume",
        "silencia": "googletv mute",
        "quita silencio": "googletv unmute"
    }
}

def save_config(device_name):
    """Guardar configuración del dispositivo"""
    config = GOOGLE_TV_CONFIG.copy()
    config["default_device"] = device_name
    
    # En una implementación real, guardaríamos esto en un archivo JSON
    # Por ahora solo retornamos la configuración actualizada
    return config

def load_config():
    """Cargar configuración guardada"""
    # En una implementación real, cargaríamos desde un archivo JSON
    # Por ahora retornamos la configuración predeterminada
    return GOOGLE_TV_CONFIG