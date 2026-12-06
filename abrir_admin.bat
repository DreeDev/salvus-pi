@echo off
title 🔒 Abrir Painel Admin Secreto (App Desktop)
echo Iniciando o Painel Admin em janela nativa segura...

:: Garante que o script rode no diretorio da pasta atual
cd /d "%~dp0"

:: Verifica e ativa o ambiente virtual
if not exist "venv\Scripts\activate.bat" (
    echo [!] Ambiente virtual nao encontrado. Execute o 'iniciar.bat' primeiro para criar.
    pause
    exit /b
)

call venv\Scripts\activate.bat
python admin_desktop.py
