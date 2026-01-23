#!/bin/bash
# Instalación rápida para usuarios con problemas de dependencias

echo "🚀 Instalación Rápida del Sistema POS Dual"
echo "=========================================="

# Crear/activar entorno virtual
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate

# Actualizar pip fundamental
echo "📈 Actualizando pip..."
python -m pip install --upgrade pip setuptools wheel

# Instalar solo lo esencial para escáner dual primero
echo "🎯 Instalando dependencias de escáner..."

# Core
pip install customtkinter==5.2.2
pip install python-dotenv==1.0.1

# Procesamiento de imagen
pip install numpy==1.24.3
pip install Pillow==10.1.0
pip install opencv-python==4.8.1.78
pip install pyzbar==0.1.9

# Escáner USB
pip install pynput==1.7.6

# Database y auth
pip install sqlalchemy==2.0.25
pip install bcrypt==4.1.2
pip install PyJWT==2.8.0

# QR codes
pip install "qrcode[pil]==7.4.2"

# PDF
pip install reportlab==4.0.8

# Excel (sin pandas por ahora)
pip install openpyxl==3.1.2
pip install xlsxwriter==3.1.9

# Instalar pandas al final como opcional
echo "📊 Intentando instalar pandas (opcional)..."
if pip install pandas==2.1.4 --no-build-isolation; then
    echo "✅ Pandas instalado correctamente"
    PYMISSING=""
else
    echo "⚠️ Pandas no instalado - el sistema funcionará sin reportes complejos"
    PYMISSING="# pandas no disponible"
fi

echo ""
echo "🎉 Instalación básica completada!"
echo ""
echo "🎮 Para iniciar:"
echo "   source venv/bin/activate"
echo "   python main.py"
echo ""
echo "📋 Para probar escáneres:"
echo "   python test_scanner_devices.py"
echo ""
echo "💡 Si necesita reportes complejos, intente:"
echo "   pip install pandas==2.1.4 --no-build-isolation"
echo ""
echo "⚠️ $PYMISSING"