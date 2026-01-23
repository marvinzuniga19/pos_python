#!/bin/bash
# Script de instalación robusto para el sistema POS con soporte dual de escáner

echo "🔧 Instalación del Sistema POS con Escáner Dual"
echo "=============================================="

# Activar entorno virtual o crearlo
if [ ! -d "venv" ]; then
    echo "📦 Creando entorno virtual..."
    python3 -m venv venv
fi

# Activar entorno virtual
echo "⚡ Activando entorno virtual..."
source venv/bin/activate

# Actualizar pip
echo "📈 Actualizando pip..."
python -m pip install --upgrade pip setuptools wheel

# Instalar dependencias en orden específico para evitar conflictos
echo "📚 Instalando dependencias base..."

# Primero las dependencias de compilación si son necesarias
echo "  📦 Instalando dependencias del sistema..."
if command -v apt-get &> /dev/null; then
    sudo apt-get update
    sudo apt-get install -y python3-dev python3-pil build-essential libgl1-mesa-glx libglib2.0-0
elif command -v yum &> /dev/null; then
    sudo yum install -y python3-devel python3-pillow gcc mesa-libGL glib2
elif command -v brew &> /dev/null; then
    brew install python3 pkg-config glfw
fi

# Instalar numpy primero (dependencia de pandas y opencv)
echo "  🔢 Instalando numpy..."
pip install numpy==1.24.3

# Instalar pandas con método alternativo si falla
echo "  📊 Instalando pandas..."
if ! pip install pandas==2.1.4; then
    echo "    ⚠️ Intentando instalación alternativa de pandas..."
    pip install --no-deps pandas==2.1.4
    pip install python-dateutil pytz
fi

# Instalar dependencias de procesamiento de imagen
echo "  🖼️ Instalando Pillow..."
pip install Pillow==10.1.0

# Instalar OpenCV
echo "  📷 Instalando OpenCV..."
pip install opencv-python==4.8.1.78

# Instalar pyzbar para códigos de barras
echo "  📦 Instalando pyzbar..."
if ! pip install pyzbar==0.1.9; then
    echo "    ⚠️ Intentando instalación con dependencias del sistema..."
    if command -v apt-get &> /dev/null; then
        sudo apt-get install -y libzbar0
    elif command -v yum &> /dev/null; then
        sudo yum install -y zbar-devel
    elif command -v brew &> /dev/null; then
        brew install zbar
    fi
    pip install pyzbar==0.1.9
fi

# Instalar dependencias de base de datos
echo "  🗄️ Instalando SQLAlchemy..."
pip install sqlalchemy==2.0.25
pip install alembic==1.13.1

# Instalar dependencias de autenticación
echo "  🔐 Instalando dependencias de autenticación..."
pip install bcrypt==4.1.2
pip install PyJWT==2.8.0
pip install python-dotenv==1.0.1

# Instalar CustomTkinter
echo "  🎨 Instalando CustomTkinter..."
pip install customtkinter==5.2.2

# Instalar dependencias de reportes
echo "  📋 Instalando dependencias de reportes..."
pip install xlsxwriter==3.1.9
pip install openpyxl==3.1.2

# Instalar reportlab para PDF
echo "  📄 Instalando ReportLab..."
pip install reportlab==4.0.8

# Instalar utilitarios
echo "  ⚙️ Instalando utilitarios..."
pip install schedule==1.2.0

# Instalar pynput para detección de escáneres USB
echo "  ⌨️ Instalando pynput para escáneres USB..."
if ! pip install pynput==1.7.6; then
    echo "    ⚠️ Intentando instalación alternativa de pynput..."
    
    # Para Linux, intentar con X11
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "    🐧 Detectado Linux, instalando dependencias X11..."
        if command -v apt-get &> /dev/null; then
            sudo apt-get install -y python3-tk python3-dev
        elif command -v yum &> /dev/null; then
            sudo yum install -y tkinter python3-devel
        fi
        pip install pynput==1.7.6
    else
        # Para Mac/Windows, intentar sin dependencias adicionales
        pip install --no-deps pynput==1.7.6
    fi
fi

# Instalar QR codes
echo "  📱 Instalando QR codes..."
pip install "qrcode[pil]==7.4.2"

# Instalar dependencias de prueba
echo "  🧪 Instalando dependencias de prueba..."
pip install pytest==7.4.3
pip install pytest-cov==4.1.0
pip install pytest-asyncio==0.21.1
pip install pytest-mock==3.12.0

echo ""
echo "✅ Instalación completada!"
echo ""
echo "🎮 Para iniciar el sistema:"
echo "   source venv/bin/activate"
echo "   python main.py"
echo ""
echo "🔧 Para probar escáneres:"
echo "   python test_scanner_devices.py"
echo ""
echo "📋 Para más información, consulte:"
echo "   - SCANNER_GUIDE.md (guía de escáneres)"
echo "   - README.md (documentación general)"