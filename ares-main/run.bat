@echo off
REM Ares v2.0 - Quick Start Script for Windows

title Administrador de Tareas Ares v2.0

echo.
echo ╔════════════════════════════════════════════════════════════╗
echo ║                                                            ║
echo ║     Administrador de Tareas Ares v2.0                    ║
echo ║     Task Manager with AI Assistant                        ║
echo ║                                                            ║
echo ╚════════════════════════════════════════════════════════════╝
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no esta instalado o no esta en PATH
    echo Descarga Python 3.10+ desde https://www.python.org
    pause
    exit /b 1
)

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creando entorno virtual...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: No se pudo crear el entorno virtual
        pause
        exit /b 1
    )
)

REM Activate virtual environment
echo Activando entorno virtual...
call venv\Scripts\activate.bat

REM Install dependencies
if not exist "venv\Lib\site-packages\PyQt6" (
    echo.
    echo Instalando dependencias (primera vez, esto puede tomar 1-2 minutos)...
    pip install --upgrade pip
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: No se pudieron instalar las dependencias
        pause
        exit /b 1
    )
)

REM Run the application
echo.
echo Iniciando Ares...
echo.

python main.py

REM If app closed normally, show message
if errorlevel 0 (
    echo.
    echo Ares se ha cerrado correctamente.
    pause
)
