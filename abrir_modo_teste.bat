@echo off
title Salvus PI - MODO TESTE (porta 5001)
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo.
echo  [TESTE] Iniciando modo de teste isolado...
echo     Dados espelhados (reais intocados) - Membro teste "Cobaia", senha "teste"
echo.
venv\Scripts\python.exe -X utf8 app.py --teste
pause
