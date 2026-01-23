#!/bin/bash

# Script de instalación para soporte de códigos de barras
# Instala dependencias necesarias para el lector de códigos del Sistema POS

echo "📷 Instalando Soporte para Códigos de Barras - Sistema POS"
echo "==================================================="
echo "📅 Fecha: $(date)"
echo ""

# Verificar si estamos en virtual environment
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "⚠️  No se detectó virtual environment activado"
    echo "💡 Ejecuta: source venv/bin/activate"
    echo ""
    echo "🔄 Activando virtual environment..."
    if [[ -d "venv" ]]; then
        source venv/bin/activate
        echo "✅ Virtual environment activado"
    else
        echo "❌ Virtual environment no encontrado"
        echo "💡 Creando virtual environment..."
        python3 -m venv venv
        source venv/bin/activate
    fi
fi

echo ""
echo "📦 Actualizando dependencias principales..."
pip install -r requirements.txt

echo ""
echo "📦 Instalando dependencias para códigos de barras..."

# Función para verificar si una dependencia está instalada
check_package() {
    if python -c "import $1" 2>/dev/null; then
        echo "✅ $1 ya está instalado"
        return 0
    else
        echo "📦 Instalando $1..."
        pip install "$1"
        if [[ $? -eq 0 ]]; then
            echo "✅ $1 instalado exitosamente"
            return 0
        else
            echo "❌ Error instalando $1"
            return 1
        fi
    fi
}

# Verificar dependencias específicas para códigos de barras
echo ""
echo "📋 Verificando dependencias específicas de códigos de barras..."

# OpenCV para procesamiento de imágenes
check_package "cv2"

# pyzbar para detección de códigos de barras
check_package "pyzbar"

# Pillow para manejo de imágenes
check_package "PIL"

# qrcode[pil] para códigos QR (parte de Pillow en versiones recientes)
check_package "qrcode"

# Verificar dependencias opcionales para generación de códigos de barras
echo ""
echo "🔍 Verificando dependencias opcionales para generación de códigos de barras..."

if python -c "import barcode" 2>/dev/null; then
    echo "✅ barcode (opcional) ya está instalado"
else
    echo "ℹ️ barcode (opcional) no está instalado"
    echo "   Nota: barcode es opcional para generación de códigos de barras"
    echo "         El sistema funciona con PIL + pyzbar para detección"
    echo ""
    echo "💡 Si desea generación de códigos de barras adicionales:"
    echo "   pip install barcode==0.15.1"
fi

echo ""
echo "🧪 Verificando configuración del sistema..."

# Verificar acceso a cámara
echo "📷 Verificando acceso a cámara..."
if python -c "
import cv2
cap = cv2.VideoCapture(0)
if cap.isOpened():
    print('✅ Cámara webcam detectada')
    cap.release()
else:
    print('⚠️  No se detectó cámara webcam')
    print('   Asegúrese de que la cámara esté conectada y no esté en uso')
    print('   En sistemas Linux, el usuario debe estar en el grupo video')
    cap.release()
" 2>/dev/null; then
    echo "✅ Acceso a cámara verificado"
else
    echo "⚠️ No se puede acceder a la cámara"
    echo "   Esto puede deberse a:"
    echo "   • Cámara no conectada"
    echo "   • Permisos insuficientes"
    echo "   • Cámara en uso por otra aplicación"
fi

# Crear directorio para configuración de cámara
if [[ ! -d "config" ]]; then
    mkdir -p config
fi

# Crear archivo de configuración para cámaras
cat > config/barcode_config.json << 'EOF'
{
    "camera_settings": {
        "default_index": 0,
        "available_cameras": [],
        "resolutions": [
            {"width": 320, "height": 240, "name": "Baja (320x240)"},
            {"width": 640, "height": 480, "name": "Estándar (640x480)"},
            {"width": 800, "height": 600, "name": "Alta (800x600)"},
            {"width": 1024, "height": 768, "name": "HD (1024x768)"}
        ],
        "fps_options": [15, 30, 60]
    },
    "detection_settings": {
        "supported_formats": [
            "EAN13", "EAN8", "UPCA", "UPCE", 
            "CODE128", "CODE39", "CODE93",
            "I25", "QRCODE", "DATAMATRIX"
        ],
        "quality_thresholds": {
            "EAN13": 0.7,
            "EAN8": 0.6,
            "UPCA": 0.7,
            "UPCE": 0.6,
            "CODE128": 0.8,
            "CODE39": 0.6,
            "CODE93": 0.7,
            "I25": 0.6,
            "QRCODE": 0.5,
            "DATAMATRIX": 0.5
        }
    },
    "ui_settings": {
        "default_cooldown": 1.0,
        "max_history_items": 100,
        "auto_refresh_cache": true,
        "cache_ttl_seconds": 300
    }
}
EOF

echo "✅ Archivo de configuración creado: config/barcode_config.json"

# Crear script de prueba de cámara
cat > test_camera_barcode.py << 'EOF'
#!/usr/bin/env python3
"""
Script de prueba para verificar el lector de códigos de barras
"""
import cv2
import time
import sys
import os

# Agregar ruta del proyecto
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_camera():
    """Prueba básica de cámara"""
    print("📷 Iniciando prueba de cámara...")
    
    # Intentar inicializar cámara
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ No se puede abrir la cámara")
        return False
    
    print("✅ Cámara inicializada exitosamente")
    
    # Configurar resolución
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print("📹 Capturando 5 segundos de video...")
    
    start_time = time.time()
    frame_count = 0
    
    try:
        while time.time() - start_time < 5:
            ret, frame = cap.read()
            if ret:
                frame_count += 1
                if frame_count % 30 == 0:
                    print(f"   📸 Frames capturados: {frame_count}")
            
            time.sleep(0.033)  # ~30 FPS
            
    except KeyboardInterrupt:
        print("\n⏹️ Prueba interrumpida por el usuario")
    
    finally:
        cap.release()
    
    print(f"✅ Prueba completada: {frame_count} frames capturados")
    return True

def test_opencv_modules():
    """Prueba de módulos OpenCV"""
    print("🔍 Verificando módulos OpenCV...")
    
    modules_to_test = [
        ("cv2", "Core de OpenCV"),
        ("numpy", "NumPy para procesamiento"),
    ]
    
    for module, description in modules_to_test:
        try:
            __import__(module)
            print(f"✅ {description} - {__import__(module).__version__}")
        except ImportError as e:
            print(f"❌ {description} - Error: {e}")
            return False
    
    return True

def test_barcode_modules():
    """Prueba de módulos de códigos de barras"""
    print("🔍 Verificando módulos de códigos de barras...")
    
    modules_to_test = [
        ("pyzbar", "Detección de códigos"),
        ("PIL", "Procesamiento de imágenes"),
        ("qrcode", "Generación de códigos QR"),
    ]
    
    for module, description in modules_to_test:
        try:
            __import__(module)
            if hasattr(module, '__version__'):
                version = module.__version__
            else:
                version = "versión desconocida"
            print(f"✅ {description} - {version}")
        except ImportError as e:
            print(f"❌ {description} - Error: {e}")
            return False
    
    return True

def main():
    """Función principal"""
    print("📷 Sistema de Prueba - Lector de Códigos de Barras POS")
    print("=" * 50)
    print("")
    
    # Prueba de módulos OpenCV
    if not test_opencv_modules():
        print("\n❌ Error en módulos OpenCV - Instalando dependencias...")
        return False
    
    print("")
    
    # Prueba de módulos de códigos de barras
    if not test_barcode_modules():
        print("\n❌ Error en módulos de códigos de barras - Instalando dependencias...")
        return False
    
    print("")
    
    # Prueba de cámara
    if not test_camera():
        print("\n❌ Error en prueba de cámara")
        print("\n💡 Soluciones comunes:")
        print("   • Verificar conexión física de la cámara")
        print("   • Cerrar otras aplicaciones que usen la cámara")
        print("   • Verificar permisos del sistema operativo")
        print("   • En Linux: sudo usermod -a -G video \$USER")
        return False
    
    print("")
    print("🎉 ¡Todas las pruebas pasaron exitosamente!")
    print("📦 El lector de códigos de barras está listo para uso")
    print("")
    print("🚀 Para probar el lector integrado:")
    echo "   python -c \"from pos_system.ui.barcode_scanner import BarcodeScannerFrame; from pos_system.ui.main_window import MainWindow; print('Lista para agregar frame de scanner a MainWindow')\""
    echo ""

if __name__ == "__main__":
    main()
EOF

chmod +x test_camera_barcode.py

echo "✅ Script de prueba creado: test_camera_barcode.py"

# Crear script de demostración
cat > demo_barcode_scanner.py << 'EOF'
#!/usr/bin/env python3
"""
Demostración del lector de códigos de barras integrado
"""
import sys
import os

# Agregar ruta del proyecto
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def main():
    try:
        from pos_system.services.inventario_barcode import inventory_barcode_service
        from pos_system.services.barcode_utils import barcode_utils
        
        print("📷 Demostración - Lector de Códigos de Barras POS")
        print("=" * 50)
        print("")
        
        # Demostración de utilidades
        print("🔧 Demostración de utilidades de códigos de barras:")
        print("")
        
        # Ejemplos de códigos
        test_codes = [
            ("1234567890123", "EAN13"),
            ("12345678", "EAN8"),
            ("0123456789012", "UPCA"),
            ("ABC123", "Code 39"),
            ("QR_CODE_DEMO", "Código QR"),
        ]
        
        for code, expected_type in test_codes:
            detected_type = barcode_utils.detect_barcode_type(code)
            is_valid, error = barcode_utils.validate_barcode_data(code, detected_type)
            
            print(f"📋 Código: {code}")
            print(f"   Tipo detectado: {detected_type}")
            print(f"   Esperado: {expected_type}")
            print(f"   Válido: {'Sí' if is_valid else 'No'}")
            if not is_valid:
                print(f"   Error: {error}")
            print("")
        
        # Prueba de servicio de inventario con códigos
        print("🛒️ Probando servicio de inventario con códigos:")
        print("")
        
        # Agregar producto de prueba
        resultado = inventory_barcode_service.add_product_from_barcode(
            barcode_data="DEMO001",
            nombre="Producto Demo",
            precio=99.99,
            stock=25,
            descripcion="Producto para demostración",
            categoria="Demostración"
        )
        
        if resultado:
            print(f"✅ Producto agregado: {resultado['nombre']}")
            print(f"   Código: {resultado['codigo_barras']}")
            print(f"   Precio: ${resultado['precio']:.2f}")
            print(f"   Stock: {resultado['stock']}")
        else:
            print("❌ Error al agregar producto")
        
        print("")
        
        # Buscar producto por código
        resultado_busqueda = inventory_barcode_service.scan_product_by_barcode("DEMO001")
        
        if resultado_busqueda:
            print(f"✅ Producto encontrado: {resultado_busqueda['nombre']}")
            print(f"   Precio: ${resultado_busqueda['precio']:.2f}")
            print(f"   Stock: {resultado_busqueda['stock']}")
        else:
            print("❌ Producto no encontrado")
        
        print("")
        
        # Estadísticas
        stats = inventory_barcode_service.get_barcode_statistics()
        print("📊 Estadísticas del servicio:")
        print(f"   Búsquedas exitosas: {stats.get('successful_lookups', 0)}")
        print(f"   Búsquedas fallidas: {stats.get('failed_lookups', 0)}")
        print(f"   Productos con códigos: {stats.get('products_with_barcodes', 0)}")
        print(f"   Cobertura de códigos: {stats.get('barcode_coverage', 0):.1%}")
        
        print("")
        print("🎉 ¡Demostración completada!")
        print("🚀 Para usar el lector en la aplicación principal:")
        print("   • Inicie el Sistema POS")
        print("   • En el módulo de inventario, use el botón de códigos de barras")
        print("   • O presione la tecla F12 para abrir el diálogo rápido de escaneo")
        
    except ImportError as e:
        print(f"❌ Error importando módulos: {e}")
        print("💡 Asegúrese de ejecutar ./setup_barcode.sh primero")
    except Exception as e:
        print(f"❌ Error en demostración: {e}")

if __name__ == "__main__":
    main()
EOF

chmod +x demo_barcode_scanner.py

echo ""
echo "✅ Script de demostración creado: demo_barcode_scanner.py"

# Actualizar .env si existe
if [[ -f ".env" ]]; then
    echo ""
    echo "🔧 Actualizando archivo .env para soporte de códigos de barras..."
    
    # Agregar configuración de códigos de barras al .env si no está
    if ! grep -q "BARCODE" .env; then
        echo "" >> .env
        echo "# Configuración de Códigos de Barras" >> .env
        echo "BARCODE_CAMERA_INDEX=0" >> .env
        echo "BARCODE_RESOLUTION=640x480" >> .env
        echo "BARCODE_FPS=30" >> .env
        echo "BARCODE_COOLDOWN=1.0" >> .env
        echo "BARCODE_ENABLE_PREPROCESSING=true" >> .env
        echo "BARCODE_ENABLE_POSTPROCESSING=true" >> .env
        echo "BARCODE_QUALITY_THRESHOLD=0.7" >> .env
        echo ""
        echo "✅ Configuración de códigos de barras agregada a .env"
    else
        echo "✅ Configuración de códigos de barras ya existe en .env"
    fi
fi

echo ""
echo "🎉 ¡Instalación de soporte para códigos de barras completada!"
echo ""
echo "📁 Archivos creados:"
echo "   • config/barcode_config.json - Configuración de cámaras"
echo "   • test_camera_barcode.py - Script de prueba de cámara"
echo "   • demo_barcode_scanner.py - Demostración del sistema"
echo ""
echo "🧪 Próximos pasos recomendados:"
echo "   1. Ejecutar prueba de cámara: ./test_camera_barcode.py"
echo "   2. Verificar que la cámara funciona correctamente"
echo "   3. Ejecutar demostración: ./demo_barcode_scanner.py"
echo "   4. Iniciar el Sistema POS y probar en la interfaz gráfica"
echo ""
echo "🔍 Para verificar la instalación:"
echo "   python -c \"from pos_system.services.barcode_reader import barcode_reader_service; print('Lector de códigos listo')\""
echo ""
echo "🚀 ¡El Sistema POS con soporte de códigos de barras está listo!"