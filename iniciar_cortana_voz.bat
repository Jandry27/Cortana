@echo off
chcp 65001 >nul
title CORTANA - Modo Voz
color 0B
cls
echo.
echo  ================================================
echo    C O R T A N A  -  Modo VOZ
echo    Di "CORTANA" para activarme
echo  ================================================
echo.

set PYTHONIOENCODING=utf-8
"C:\Users\PC\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\python.exe" -X utf8 main.py --voz

echo.
pause
