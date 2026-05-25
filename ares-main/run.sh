#!/bin/bash

# Administrador de Tareas Ares v2.0 - Quick Start Script for macOS/Linux

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                                                            ║"
echo "║     Administrador de Tareas Ares v2.0                    ║"
echo "║     Task Manager with AI Assistant                        ║"
echo "║                                                            ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if Python 3.10+ is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 no está instalado"
    echo "Instala Python 3.10+ desde https://www.python.org"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "Python detectado: $PYTHON_VERSION"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "ERROR: No se pudo crear el entorno virtual"
        exit 1
    fi
fi

# Activate virtual environment
echo "Activando entorno virtual..."
source venv/bin/activate

# Install dependencies
if [ ! -d "venv/lib/python*/site-packages/PyQt6" ]; then
    echo ""
    echo "Instalando dependencias (primera vez, esto puede tomar 1-2 minutos)..."
    pip install --upgrade pip
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "ERROR: No se pudieron instalar las dependencias"
        exit 1
    fi
fi

# Run the application
echo ""
echo "Iniciando Ares..."
echo ""

python main.py

# Show message when app closes
echo ""
echo "Ares se ha cerrado."
echo ""
