# -*- coding: utf-8 -*-
"""Google TV/Chromecast plugin.

    Este plugin controla dispositivos Google TV y Chromecast
    en la red local.

    Comandos disponibles:
    >googletv scan          - Escanear dispositivos disponibles
    >googletv list          - Listar dispositivos encontrados
    >googletv connect [nombre] - Conectar a un dispositivo
    >googletv play [url]    - Reproducir contenido (YouTube, Netflix, etc.)
    >googletv pause         - Pausar reproducción
    >googletv resume        - Reanudar reproducción
    >googletv stop          - Detener reproducción
    >googletv volume [1-100] - Ajustar volumen (1-100)
    >googletv mute          - Silenciar
    >googletv unmute        - Quitar silencio
    >googletv status        - Ver estado del dispositivo
    >googletv info          - Ver información del dispositivo
    >googletv disconnect    - Desconectar del dispositivo

    @Author: Cortana AI
    @Date: Diciembre 2024
"""

from colorama import Fore
from plugin import plugin, require
import pychromecast
import time
from typing import Dict, List, Optional
import threading


@require(network=True)
@plugin("googletv")
class GoogleTV:
    def __call__(self, jarvis, s):
        self.jarvis = jarvis
        self.command = s.strip().lower()
        self.main()

    def __init__(self):
        self.discovered_devices = {}
        self.current_cast = None
        self.browser = None
        self.scan_thread = None
        self.scanning = False

    def main(self):
        """Manejador principal de comandos"""
        if not self.command:
            self.show_help()
            return

        parts = self.command.split()
        cmd = parts[0]
        args = parts[1:] if len(parts) > 1 else []

        try:
            if cmd == "scan":
                self.scan_devices()
            elif cmd == "list":
                self.list_devices()
            elif cmd == "connect":
                if args:
                    self.connect_device(args[0])
                else:
                    self.jarvis.say("Por favor especifica el nombre del dispositivo: googletv connect [nombre]")
            elif cmd == "play":
                if args:
                    self.play_content(' '.join(args))
                else:
                    self.jarvis.say("Por favor especifica URL o contenido: googletv play [url/búsqueda]")
            elif cmd == "pause":
                self.pause()
            elif cmd == "resume":
                self.resume()
            elif cmd == "stop":
                self.stop()
            elif cmd == "volume":
                if args:
                    try:
                        volume = int(args[0])
                        self.set_volume(volume)
                    except ValueError:
                        self.jarvis.say("Volumen debe ser un número entre 1 y 100")
                else:
                    self.jarvis.say("Por favor especifica volumen: googletv volume [1-100]")
            elif cmd == "mute":
                self.mute()
            elif cmd == "unmute":
                self.unmute()
            elif cmd == "status":
                self.show_status()
            elif cmd == "info":
                self.show_info()
            elif cmd == "disconnect":
                self.disconnect()
            elif cmd == "help":
                self.show_help()
            else:
                self.jarvis.say(f"Comando no reconocido: {cmd}")
                self.show_help()
        except Exception as e:
            self.jarvis.say(f"Error: {str(e)}")

    def show_help(self):
        """Mostrar ayuda"""
        help_text = """
Comandos Google TV:
  scan          - Escanear dispositivos en la red
  list          - Listar dispositivos encontrados
  connect [nombre] - Conectar a un dispositivo
  play [url/búsqueda] - Reproducir contenido
  pause         - Pausar reproducción
  resume        - Reanudar reproducción
  stop          - Detener reproducción
  volume [1-100] - Ajustar volumen
  mute          - Silenciar
  unmute        - Quitar silencio
  status        - Ver estado actual
  info          - Ver información del dispositivo
  disconnect    - Desconectar
  help          - Mostrar esta ayuda

Ejemplos:
  >googletv scan
  >googletv connect "Sala TV"
  >googletv play "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  >googletv volume 50
  >googletv pause
        """
        self.jarvis.say(help_text)

    def scan_devices(self):
        """Escanear dispositivos en la red"""
        self.jarvis.say("Escaneando dispositivos Google TV/Chromecast...")
        
        try:
            # Escanear dispositivos
            chromecasts, self.browser = pychromecast.get_chromecasts()
            
            if not chromecasts:
                self.jarvis.say("No se encontraron dispositivos Google TV/Chromecast")
                self.jarvis.say("Asegúrate de que:")
                self.jarvis.say("1. El TV esté encendido")
                self.jarvis.say("2. Esté en la misma red WiFi")
                self.jarvis.say("3. El firewall permita comunicación (puerto 8009)")
                return
            
            self.discovered_devices = {}
            for cc in chromecasts:
                device_info = {
                    'name': cc.device.friendly_name,
                    'model': cc.device.model_name,
                    'manufacturer': cc.device.manufacturer,
                    'uuid': cc.device.uuid,
                    'ip': cc.host,
                    'port': cc.port,
                    'cast': cc
                }
                self.discovered_devices[cc.device.friendly_name] = device_info
            
            self.jarvis.say(f"Encontrados {len(self.discovered_devices)} dispositivo(s):")
            for name in self.discovered_devices.keys():
                self.jarvis.say(f"  • {name}")
            
        except Exception as e:
            self.jarvis.say(f"Error al escanear: {str(e)}")

    def list_devices(self):
        """Listar dispositivos encontrados"""
        if not self.discovered_devices:
            self.jarvis.say("No hay dispositivos guardados. Usa 'googletv scan' primero.")
            return
        
        self.jarvis.say(f"Dispositivos encontrados ({len(self.discovered_devices)}):")
        for name, info in self.discovered_devices.items():
            self.jarvis.say(f"\n{name}:")
            self.jarvis.say(f"  Modelo: {info['model']}")
            self.jarvis.say(f"  IP: {info['ip']}")
            self.jarvis.say(f"  Estado: {'Conectado' if self.current_cast and self.current_cast.device.friendly_name == name else 'Disponible'}")

    def connect_device(self, device_name):
        """Conectar a un dispositivo específico"""
        if device_name not in self.discovered_devices:
            self.jarvis.say(f"Dispositivo '{device_name}' no encontrado")
            self.jarvis.say("Usa 'googletv scan' para buscar dispositivos")
            return
        
        try:
            device_info = self.discovered_devices[device_name]
            
            # Desconectar si ya hay una conexión
            if self.current_cast:
                self.current_cast.disconnect()
            
            # Conectar al nuevo dispositivo
            self.current_cast = device_info['cast']
            self.current_cast.wait()
            
            self.jarvis.say(f"Conectado a {device_name}")
            self.jarvis.say(f"IP: {device_info['ip']}")
            self.jarvis.say(f"Modelo: {device_info['model']}")
            
        except Exception as e:
            self.jarvis.say(f"Error al conectar: {str(e)}")

    def play_content(self, content):
        """Reproducir contenido en el dispositivo conectado"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado. Usa 'googletv connect [nombre]' primero.")
            return
        
        try:
            self.jarvis.say(f"Reproduciendo: {content}")
            
            # Para URLs de YouTube
            if "youtube.com" in content or "youtu.be" in content:
                self.current_cast.media_controller.play_media(content, "video/mp4")
            else:
                # Intentar reproducir como URL genérica
                self.current_cast.media_controller.play_media(content, "video/mp4")
            
            # Esperar a que comience la reproducción
            time.sleep(2)
            self.jarvis.say("Reproducción iniciada")
            
        except Exception as e:
            self.jarvis.say(f"Error al reproducir: {str(e)}")

    def pause(self):
        """Pausar reproducción"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            self.current_cast.media_controller.pause()
            self.jarvis.say("Reproducción pausada")
        except Exception as e:
            self.jarvis.say(f"Error al pausar: {str(e)}")

    def resume(self):
        """Reanudar reproducción"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            self.current_cast.media_controller.play()
            self.jarvis.say("Reproducción reanudada")
        except Exception as e:
            self.jarvis.say(f"Error al reanudar: {str(e)}")

    def stop(self):
        """Detener reproducción"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            self.current_cast.media_controller.stop()
            self.jarvis.say("Reproducción detenida")
        except Exception as e:
            self.jarvis.say(f"Error al detener: {str(e)}")

    def set_volume(self, volume_level):
        """Ajustar volumen (1-100)"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            # Convertir a float entre 0 y 1
            volume = max(0, min(100, volume_level)) / 100.0
            self.current_cast.set_volume(volume)
            self.jarvis.say(f"Volumen ajustado a {volume_level}%")
        except Exception as e:
            self.jarvis.say(f"Error al ajustar volumen: {str(e)}")

    def mute(self):
        """Silenciar dispositivo"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            self.current_cast.set_volume_muted(True)
            self.jarvis.say("Dispositivo silenciado")
        except Exception as e:
            self.jarvis.say(f"Error al silenciar: {str(e)}")

    def unmute(self):
        """Quitar silencio"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            self.current_cast.set_volume_muted(False)
            self.jarvis.say("Silencio desactivado")
        except Exception as e:
            self.jarvis.say(f"Error al quitar silencio: {str(e)}")

    def show_status(self):
        """Mostrar estado del dispositivo conectado"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            status = self.current_cast.status
            media_status = self.current_cast.media_controller.status
            
            self.jarvis.say(f"Estado de {self.current_cast.device.friendly_name}:")
            self.jarvis.say(f"  Volumen: {int(status.volume_level * 100)}%")
            self.jarvis.say(f"  Silenciado: {'Sí' if status.volume_muted else 'No'}")
            
            if media_status:
                self.jarvis.say(f"  Reproduciendo: {media_status.content_id or 'Nada'}")
                self.jarvis.say(f"  Estado: {media_status.player_state}")
            else:
                self.jarvis.say("  No hay contenido reproduciéndose")
                
        except Exception as e:
            self.jarvis.say(f"Error al obtener estado: {str(e)}")

    def show_info(self):
        """Mostrar información del dispositivo conectado"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            device = self.current_cast.device
            
            self.jarvis.say(f"Información de {device.friendly_name}:")
            self.jarvis.say(f"  Modelo: {device.model_name}")
            self.jarvis.say(f"  Fabricante: {device.manufacturer}")
            self.jarvis.say(f"  UUID: {device.uuid}")
            self.jarvis.say(f"  IP: {self.current_cast.host}:{self.current_cast.port}")
            self.jarvis.say(f"  Tipo: {device.cast_type}")
            
        except Exception as e:
            self.jarvis.say(f"Error al obtener información: {str(e)}")

    def disconnect(self):
        """Desconectar del dispositivo actual"""
        if not self.current_cast:
            self.jarvis.say("No hay dispositivo conectado")
            return
        
        try:
            device_name = self.current_cast.device.friendly_name
            self.current_cast.disconnect()
            self.current_cast = None
            self.jarvis.say(f"Desconectado de {device_name}")
        except Exception as e:
            self.jarvis.say(f"Error al desconectar: {str(e)}")

    def __del__(self):
        """Limpiar al destruir el objeto"""
        if self.browser:
            self.browser.stop_discovery()
        if self.current_cast:
            self.current_cast.disconnect()