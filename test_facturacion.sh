#!/bin/bash

# Script de prueba de generación de facturas
echo "🧾 Probando Sistema de Facturación"

cd "$(dirname "$0")"

# Activar virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✅ Entorno virtual activado"
else
    echo "❌ Entorno virtual no encontrado. Ejecute ./install.sh primero"
    exit 1
fi

# Ejecutar prueba de facturación
echo "🧪 Ejecutando prueba de facturación..."
python3 test_invoice.py

if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 Prueba de facturación completada exitosamente!"
    echo ""
    echo "📁 Facturas generadas:"
    ls -la facturas/
    echo ""
    echo "🚀 Para probar en la aplicación:"
    echo "   ./start.sh"
    echo "   - Inicie sesión"
    echo "   - Haga clic en '🧾 Facturas'"
    echo ""
else
    echo "❌ Error en prueba de facturación"
fi