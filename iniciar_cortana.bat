@echo off
chcp 65001 >nul
title CORTANA - Asistente Virtual
color 0B
cls
echo.
echo  ================================================
echo    C O R T A N A  -  Asistente Virtual v2.0
echo    Motor: Jarvis Engine + LLM + Whisper + TTS
echo  ================================================
echo.
echo  Iniciando en modo TEXTO...
echo  Escribe "ayuda" para ver todos los comandos.
echo  Para modo VOZ: usa iniciar_cortana_voz.bat
echo.

set PYTHONIOENCODING=utf-8
".\.venv\Scripts\python.exe" -X utf8 main.py --texto

echo.
echo  Cortana desconectada.
pause
