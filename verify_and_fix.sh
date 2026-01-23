#!/bin/bash

# Script rápido para verificar y reparar el sistema POS
echo "🔧 Sistema POS v2.0 - Verificación y Reparación"

cd "$(dirname "$0")"

# Activar virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✅ Entorno virtual activado"
else
    echo "❌ Entorno virtual no encontrado. Ejecute ./install.sh primero"
    exit 1
fi

# Ejecutar pruebas completas
echo "🧪 Ejecutando pruebas del sistema..."
python3 test_system.py

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Sistema está perfectamente configurado!"
    echo ""
    echo "🚀 Para iniciar la aplicación:"
    echo "   ./start.sh"
    echo ""
    echo "🔐 Acceso:"
    echo "   Usuario: admin"
    echo "   Contraseña: admin123"
    echo ""
    echo "📁 Base de datos:"
    echo "   pos_system.db ($(ls -lh pos_system.db 2>/dev/null | awk '{print $5}' || echo 'no existe'))"
else
    echo ""
    echo "❌ Se encontraron problemas. Ejecute:"
    echo "   ./install.sh"
fi