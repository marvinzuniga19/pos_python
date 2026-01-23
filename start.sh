#!/bin/bash

# Script de inicio para Sistema POS v2.0 - SQLite
echo "🚀 Iniciando Sistema de Punto de Venta v2.0 (SQLite)"

# Cambiar al directorio del script
cd "$(dirname "$0")"

# Activar virtual environment
if [ -d "venv" ]; then
    echo "🔧 Activando entorno virtual..."
    source venv/bin/activate
else
    echo "❌ Entorno virtual no encontrado. Ejecute ./install.sh primero"
    exit 1
fi

# Verificar sistema
echo "🔍 Verificando sistema..."
python3 check_system.py
if [ $? -ne 0 ]; then
    echo "❌ Hay problemas en el sistema. Corríjalos antes de continuar."
    read -p "Presione Enter para salir..."
    exit 1
fi

echo ""
echo "✅ Sistema listo. Iniciando aplicación..."
echo ""

# Iniciar aplicación
python3 main.py

echo ""
echo "👋 Aplicación cerrada."