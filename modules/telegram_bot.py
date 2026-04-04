# ============================================================
# CORTANA JARVIS - modules/telegram_bot.py
# Módulo de Conexión Remota Global
# ============================================================

import telebot
import os
import tempfile
import logging
from colorama import Fore, Style
from config.settings import TELEGRAM_TOKEN as TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USERS as TELEGRAM_ALLOWED_USER_LIST

# Compatibilidad: extraer el primer usuario permitido como string para la verificación
TELEGRAM_ALLOWED_USER = str(TELEGRAM_ALLOWED_USER_LIST[0]) if TELEGRAM_ALLOWED_USER_LIST else ""
# Nota: el import de listener._transcribir se hace lazy dentro de recibe_audio()

logger = logging.getLogger("cortana.telegram")

def es_usuario_permitido(username: str) -> bool:
    """Verifica seguridad para que un extraño no use tu PC."""
    if not TELEGRAM_ALLOWED_USER:
        return True # Si no configuraste usuario, deja pasar todo (Modo test)
        
    permitido = TELEGRAM_ALLOWED_USER.replace("@", "").lower()
    solicitante = (username or "").lower()
    return permitido == solicitante

def arrancar_telegram(callback_procesar):
    """
    Inicia el polling de Telegram. 
    `callback_procesar` es la función del motor central (Cerebro) a la que le enviamos la orden.
    """
    if not TELEGRAM_BOT_TOKEN:
        print(f"{Fore.RED}[Sistema/Telegram] Token no configurado. Saltando arranque de Telegram.{Style.RESET_ALL}")
        return

    try:
        bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)
        # Validar token antes de iniciar polling
        bot.get_me()
        print(f"{Fore.GREEN}[Cortana] Escaner de Telegram en línea. Lista para recibir mensajes.{Style.RESET_ALL}")
    except Exception as e:
        logger.error(f"Error conectando a Telegram: {e}")
        return

    @bot.message_handler(commands=['start'])
    def envia_bienvenida(message):
        if not es_usuario_permitido(message.from_user.username):
            bot.reply_to(message, "Acceso denegado. No eres mi Jefe.")
            return
            
        bot.reply_to(message, "En línea, Jefe. Aquí Cortana. Dime, ¿qué necesitas en el sistema base?")

    @bot.message_handler(func=lambda message: True, content_types=['text'])
    def recibe_texto(message):
        if not es_usuario_permitido(message.from_user.username):
            return

        texto = message.text
        # Guardar chat_id para el notificador
        chat_id = str(message.chat.id)
        try:
            with open("config/telegram_chat_id.txt", "w") as f:
                f.write(chat_id)
        except Exception:
            pass

        bot.reply_to(message, "Procesando orden...")
        
        # Enviar al cerebro (main.py > procesar_comando)
        respuesta = callback_procesar(texto)
        
        if respuesta:
            bot.reply_to(message, respuesta)

    @bot.message_handler(content_types=['voice', 'audio'])
    def recibe_audio(message):
        if not es_usuario_permitido(message.from_user.username):
            return

        # Guardar chat_id para el notificador
        chat_id = str(message.chat.id)
        try:
            with open("config/telegram_chat_id.txt", "w") as f:
                f.write(chat_id)
        except Exception:
            pass

        bot.reply_to(message, "Descargando voz asegurada...")
        try:
            # Descargar archivo de voz de Telegram (formato .ogg típicamente)
            file_info = bot.get_file(message.voice.file_id)
            descarga = bot.download_file(file_info.file_path)
            
            # Guardar a un archivo temporal local
            tmp = tempfile.NamedTemporaryFile(suffix=".ogg", delete=False)
            tmp.write(descarga)
            tmp.close()
            
            # Usar nuestro Whisper interno para entender el audio de Telegram
            bot.reply_to(message, "Traduciendo audio...")
            from modules.listener import _transcribir
            texto_traducido = _transcribir(tmp.name)
            
            bot.reply_to(message, f"[{texto_traducido}]\nProcesando...")
            
            # Ejecutar el comando en el sistema PC
            respuesta = callback_procesar(texto_traducido)
            if respuesta:
                bot.reply_to(message, respuesta)
                
        except Exception as e:
            bot.reply_to(message, f"Ups, falló la desencriptación del audio: {str(e)}")

    # Iniciar polling con manejo de errores de autenticación
    try:
        bot.infinity_polling(timeout=10, long_polling_timeout=5)
    except Exception as e:
        logger.error(f"Telegram polling detenido: {e}")
        print(f"{Fore.RED}[Telegram] Bot desconectado: {e}{Style.RESET_ALL}")
