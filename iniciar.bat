@echo off
title 🐾 Pets de Produtividade — Servidor MVP
cls
echo ============================================================
echo   🐾 PETS DE PRODUTIVIDADE — SISTEMA MVP
echo   Iniciando o servidor Flask e tunnel Ngrok...
echo ============================================================
echo.

:: Garante que o script rode no diretorio da pasta atual
cd /d "%~dp0"

:: Verifica se o ambiente virtual (venv) existe
if not exist "venv\Scripts\activate.bat" (
    echo [!] Ambiente virtual nao encontrado. Criando um novo 'venv'...
    python -m venv venv
    if %ERRORLEVEL% NEQ 0 (
        echo [X] Erro ao criar ambiente virtual. Verifique se o Python esta instalado corretamente.
        pause
        exit /b
    )
    echo [!] Ambiente virtual criado com sucesso.
)

:: Ativa o ambiente virtual
call venv\Scripts\activate.bat

:: Instala as dependencias se o requirements.txt existir
if exist "requirements.txt" (
    echo [!] Verificando/Instalando dependencias...
    pip install -r requirements.txt -q
)

:: Executa a aplicacao Python
python app.py

:: Se a aplicacao for encerrada ou der erro, mantem a janela aberta
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [!] Ocorreu um erro ou o servidor foi encerrado.
    pause
)
