# ============================================================
# CORTANA JARVIS - modules/telegram_notifier.py
# Módulo de Notificaciones Automáticas a Telegram
# ============================================================

import telebot
import logging
from colorama import Fore, Style
from config.settings import TELEGRAM_TOKEN as TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USERS as TELEGRAM_ALLOWED_USER_LIST

logger = logging.getLogger("cortana.telegram_notifier")

# Compatibilidad: extraer el primer usuario permitido como string para la verificación
TELEGRAM_ALLOWED_USER = str(TELEGRAM_ALLOWED_USER_LIST[0]) if TELEGRAM_ALLOWED_USER_LIST else ""

class TelegramNotifier:
    """Clase para enviar notificaciones automáticas a Telegram"""
    
    _instance = None
    _bot = None
    _chat_id = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TelegramNotifier, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        if not TELEGRAM_BOT_TOKEN:
            print(f"{Fore.YELLOW}[Telegram Notifier] Token no configurado. Notificaciones desactivadas.{Style.RESET_ALL}")
            self._bot = None
            self._initialized = True
            return
            
        try:
            self._bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)
            # Obtener información del bot para validar token
            bot_info = self._bot.get_me()
            print(f"{Fore.GREEN}[Telegram Notifier] Bot conectado: @{bot_info.username}{Style.RESET_ALL}")
            
            # Intentar obtener el chat ID del usuario permitido
            self._chat_id = self._get_chat_id()
            
        except Exception as e:
            logger.error(f"Error inicializando Telegram Notifier: {e}")
            print(f"{Fore.RED}[Telegram Notifier] Error de conexión: {e}{Style.RESET_ALL}")
            self._bot = None
            
        self._initialized = True
    
    def _get_chat_id(self):
        """Intenta obtener el chat ID numérico del archivo local."""
        try:
            import os
            filepath = "config/telegram_chat_id.txt"
            if os.path.exists(filepath):
                with open(filepath, "r") as f:
                    chat_id = f.read().strip()
                if chat_id:
                    return chat_id
            return None
        except Exception as e:
            logger.error(f"Error obteniendo chat ID del archivo local: {e}")
            return None
    
    def send_notification(self, message: str, chat_id: str = None):
        """
        Envía una notificación a Telegram
        
        Args:
            message: Mensaje a enviar
            chat_id: ID del chat (si es None, intenta usar el usuario configurado)
        """
        if not self._bot:
            print(f"{Fore.YELLOW}[Telegram Notifier] Bot no disponible. Mensaje no enviado: {message[:50]}...{Style.RESET_ALL}")
            return False
            
        try:
            # Si no se especifica chat_id, volvemos a leer el archivo por si acaso
            if not chat_id:
                chat_id = self._get_chat_id()

            if not chat_id:
                print(f"{Fore.YELLOW}[Telegram Notifier] No se encontró un chat_id válido. Envíale un mensaje (como 'hola') al bot de Telegram primero para registrarte.{Style.RESET_ALL}")
                return False
            
            # Enviar mensaje usando chat ID numérico
            self._bot.send_message(chat_id, message, timeout=15)
            print(f"{Fore.GREEN}[Telegram Notifier] Mensaje enviado a Telegram.{Style.RESET_ALL}")
            return True
            
        except Exception as e:
            logger.error(f"Error enviando notificación a Telegram: {e}")
            print(f"{Fore.RED}[Telegram Notifier] Advertencia: Error de red o timeout enviando mensaje ({e}).{Style.RESET_ALL}")
            return False
    
    def send_response(self, user_query: str, cortana_response: str):
        """
        Envía una respuesta completa (consulta + respuesta) a Telegram
        
        Args:
            user_query: Consulta del usuario
            cortana_response: Respuesta de Cortana
        """
        if not self._bot:
            return False
            
        try:
            # Formatear el mensaje para Telegram
            message = f"📱 *Consulta desde Terminal:*\n`{user_query}`\n\n🤖 *Respuesta de Cortana:*\n{cortana_response}"
            
            # Limitar el tamaño del mensaje para Telegram (4096 caracteres máximo)
            if len(message) > 4000:
                message = message[:4000] + "\n\n... (mensaje truncado)"
            
            return self.send_notification(message)
            
        except Exception as e:
            logger.error(f"Error enviando respuesta a Telegram: {e}")
            return False

# Instancia global
telegram_notifier = TelegramNotifier()

import threading

def send_to_telegram(message: str, chat_id: str = None) -> bool:
    """Función de conveniencia para enviar mensajes a Telegram en segundo plano"""
    threading.Thread(target=telegram_notifier.send_notification, args=(message, chat_id), daemon=True).start()
    return True

def send_response_to_telegram(user_query: str, cortana_response: str) -> bool:
    """Función de conveniencia para enviar respuestas completas a Telegram en segundo plano"""
    threading.Thread(target=telegram_notifier.send_response, args=(user_query, cortana_response), daemon=True).start()
    return True