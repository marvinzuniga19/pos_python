#!/bin/bash

# Script para iniciar el entorno virtual y ejecutar main.py

# Verificar si existe el entorno virtual
if [ ! -d "venv" ]; then
    echo "❌ El entorno virtual 'venv' no existe."
    echo "Por favor, cree el entorno virtual primero:"
    echo "  python3 -m venv venv"
    echo "  source venv/bin/activate"
    echo "  pip install -r requirements.txt"
    exit 1
fi

# Activar el entorno virtual
echo "🔧 Activando entorno virtual..."
source venv/bin/activate

# Verificar si main.py existe
if [ ! -f "main.py" ]; then
    echo "❌ No se encuentra el archivo main.py"
    exit 1
fi

# Ejecutar main.py
echo "🚀 Iniciando aplicación..."
python main.py