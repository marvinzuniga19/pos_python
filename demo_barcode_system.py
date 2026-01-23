#!/usr/bin/env python3
"""
Demostración completa del Sistema POS v2.1 con soporte de códigos de barras
"""
import sys
import os
import time

# Agregar ruta del proyecto
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def main():
    try:
        print("🚀 Sistema POS v2.1 - Demostración con Soporte de Códigos de Barras")
        print("=" * 60)
        print("")
        
        # Importar servicios
        print("📦 Importando servicios...")
        from pos_system.services.inventario_barcode import inventory_barcode_service
        from pos_system.services.barcode_reader import BarcodeReaderService
        from pos_system.services.barcode_utils import barcode_utils
        from pos_system.config import get_config
        
        print("✅ Servicios importados exitosamente")
        print("")
        
        # Mostrar configuración
        print("⚙️ Configuración actual:")
        config = get_config()
        print(f"   IVA: {config.get_iva_porcentaje()}%")
        print(f"   Directorio de facturas: {config.get('FACTURAS_DIR')}")
        print("")
        
        # Demostración 1: Utilidades de códigos de barras
        print("🔧 Demostración 1: Utilidades de Códigos de Barras")
        print("-" * 40)
        
        test_codes = [
            ("1234567890123", "EAN13"),
            ("12345678", "EAN8"), 
            ("0123456789012", "UPCA"),
            ("ABC123XYZ", "Code 39"),
            ("QR_CODE_DEMO", "QR Code"),
            ("123-456-789", "Genérico"),
        ]
        
        print("Análisis de códigos de prueba:")
        for code, expected_type in test_codes:
            detected_type = barcode_utils.detect_barcode_type(code)
            result = barcode_utils.validate_barcode_data(code, detected_type)
            is_valid = result['is_valid']
            error_msg = result['error']
            
            print(f"📋 Código: {code:16}")
            print(f"   Tipo detectado: {detected_type}")
            print(f"   Tipo esperado: {expected_type}")
            print(f"   Válido: {'Sí' if is_valid else 'No'}")
            if not is_valid:
                print(f"   Error: {error_msg}")
            print("")
        
        print("🎯 Formatos soportados:")
        print("   • EAN13: 13 dígitos (productos retail)")
        print("   • EAN8: 8 dígitos (productos pequeños)")
        print("   • UPCA: 12 dígitos (EE.UU. y Canadá)")
        print("   • Code 39: Alfanumérico (logística)")
        print("   • Code 128: ASCII completo (muy versátil)")
        print("   • QR Code: 2D (varios datos)")
        print("   • DataMatrix: 2D (alta densidad)")
        print("")
        
        # Demostración 2: Gestión de productos con códigos
        print("🛒️ Demostración 2: Gestión de Productos con Códigos")
        print("-" * 45)
        
        # Agregar productos de prueba
        productos_demo = [
{
                "barcode_data": "PROD001", 
                "nombre": "USB-C Hub",
                "precio": 45.50,
                "stock": 25,
                "descripcion": "Hub multi-conector USB-C",
                "categoria": "Accesorios"
            },
            {
                "barcode_data": "PROD002", 
                "nombre": "Mouse Gamer RGB",
                "precio": 79.99,
                "stock": 15,
                "descripcion": "Mouse gaming con iluminación RGB",
                "categoria": "Accesorios"
            },
            {
                "barcode_data": "PROD003",
                "nombre": "Teclado Mecánico RGB",
                "precio": 129.99,
                "stock": 8,
                "descripcion": "Teclado mecánico con retroiluminación",
                "categoria": "Accesorios"
            }
        ]
        
        print("Agregando productos de demostración:")
        for i, producto_data in enumerate(productos_demo, 1):
            resultado = inventory_barcode_service.add_product_from_barcode(**producto_data)
            if resultado:
                print(f"✅ {i}. {resultado['nombre']} (${resultado['precio']:.2f}) - Código: {resultado['codigo_barras']}")
            else:
                print(f"❌ {i}. Error agregando producto: {producto_data['barcode']}")
        
        print("")
        
        # Demostración 3: Búsqueda por códigos
        print("🔍 Demostración 3: Búsqueda por Códigos")
        print("-" * 40)
        
        print("Buscando productos por códigos de barras:")
        
        # Buscar productos existentes
        for codigo in ["PROD001", "PROD002", "NONEXISTENT"]:
            resultado = inventory_barcode_service.scan_product_by_barcode(codigo)
            if resultado:
                print(f"✅ Encontrado: {resultado['nombre']} - Stock: {resultado['stock']} - Código: {resultado['codigo_barras']}")
            else:
                print(f"❌ No encontrado: {codigo}")
        
        print("")
        
        # Demostración 4: Actualización de stock
        print("📊 Demostración 4: Actualización de Stock")
        print("-" * 40)
        
        # Actualizar stock de productos
        actualizaciones = [
            ("PROD001", 3),   # Aumentar laptop
            ("PROD002", -2),  # Reducir mouse
            ("NONEXISTENT", 5)  # Producto no existe
        ]
        
        for codigo, cantidad in actualizaciones:
            exito = inventory_barcode_service.update_product_stock_from_barcode(codigo, cantidad)
            if exito:
                if cantidad > 0:
                    print(f"✅ Stock aumentado en {cantidad} unidades para {codigo}")
                else:
                    print(f"✅ Stock reducido en {abs(cantidad)} unidades para {codigo}")
            else:
                print(f"❌ Error actualizando stock para {codigo}")
        
        # Verificar estado final
        for codigo in ["PROD001", "PROD002"]:
            resultado = inventory_barcode_service.scan_product_by_barcode(codigo)
            if resultado:
                print(f"📊 Stock final de {resultado['nombre']}: {resultado['stock']} unidades")
        
        print("")
        
        # Demostración 5: Estadísticas
        print("📊 Demostración 5: Estadísticas del Sistema")
        print("-" * 40)
        
        stats = inventory_barcode_service.get_barcode_statistics()
        
        print(f"📈 Búsquedas exitosas: {stats.get('successful_lookups', 0)}")
        print(f"❌ Búsquedas fallidas: {stats.get('failed_lookups', 0)}")
        print(f"📦 Productos totales: {stats.get('total_products', 0)}")
        print(f"📋 Productos con códigos: {stats.get('products_with_barcodes', 0)}")
        print(f"📈 Cobertura de códigos: {stats.get('barcode_coverage', 0):.1%}")
        print(f"📦 Productos agregados: {stats.get('products_added', 0)}")
        print(f"📦 Stocks actualizados: {stats.get('products_updated', 0)}")
        print(f"⏱️ Tiempo de sesión: {stats.get('session_duration_minutes', 0):.1f} minutos")
        
        print("")
        
        # Demostración 6: Prueba de validación de códigos
        print("🔍 Demostración 6: Validación de Códigos")
        print("-" * 45)
        
        invalid_barcodes = [
            "12345",           # Muy corto
            "12345678901234", # EAN13 con 14 dígitos
            "ABCDEFGHIJKL", # Caracteres no numéricos para EAN13
            "TEST@123",        # Caracteres especiales
            ""                  # Vacío
        ]
        
        print("Validando códigos inválidos:")
        for barcode in invalid_barcodes:
            result = barcode_utils.validate_barcode_data(barcode, None)
            is_valid = result['is_valid']
            error_msg = result['error']
            print(f"❌ '{barcode}': {error_msg if not is_valid else 'Válido'}")
        
        print("")
        
        # Demostración 7: Importación masiva
        print("📥 Demostración 7: Importación Masiva")
        print("-" * 45)
        
        # Lista de productos para importación masiva
        batch_products = [
            {"barcode": "BATCH001", "nombre": "Producto Batch 1", "precio": 25.0, "stock": 50},
            {"barcode": "BATCH002", "nombre": "Producto Batch 2", "precio": 35.0, "stock": 30},
            {"barcode": "INVALID", "nombre": "", "precio": -10.0, "stock": 0},  # Invalido
        ]
        
        resultado = inventory_barcode_service.batch_import_from_barcodes(batch_products)
        
        print(f"📊 Resultados de importación:")
        print(f"   Total: {resultado['total']}")
        print(f"   Importados: {resultado['importados']}")
        print(f"   Fallidos: {resultado['fallidos']}")
        
        if resultado['errores']:
            print(f"   Errores:")
            for error in resultado['errores']:
                print(f"     • {error}")
        
        print("")
        
        # Demostración 8: Prueba de cámaras (si está disponible)
        print("📷 Demostración 8: Prueba de Cámaras")
        print("-" * 45)
        
        # Verificar si hay cámara disponible
        try:
            import cv2
            
            cap = cv2.VideoCapture(0)
            if cap.isOpened():
                print("✅ Cámara detectada")
                
                # Obtener información de la cámara
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH, 640))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT, 480))
                fps = cap.get(cv2.CAP_PROP_FPS, 30)
                
                print(f"   Resolución: {width}x{height}")
                print(f"   FPS: {fps}")
                
                # Liberar cámara
                cap.release()
            else:
                print("⚠️ No se detectó cámara")
                
                print("💡 Para usar el lector de códigos de barras:")
                print("   1. Asegúrese de tener una cámara conectada")
                print("   2. No esté en uso por otra aplicación")
                print("   3. En Linux: sudo usermod -a -G video \$USER")
                
        except ImportError:
            print("⚠️ OpenCV no disponible - Instalación requerida para prueba de cámara")
        
        except Exception as e:
            print(f"⚠️ Error verificando cámara: {e}")
        
        print("")
        print("🎉 ¡Demostración completada!")
        print("=" * 60)
        print("")
        print("🚀 Características demostradas:")
        print("   ✅ Detección automática de códigos de barras")
        print("   ✅ Validación y formateo por tipo")
        print("   ✅ Gestión de inventario con códigos")
        print("   ✅ Actualización de stock")
        print("   ✅ Estadísticas y reportes")
        print("   ✅ Importación masiva")
        print("   ✅ Integración con sistema POS existente")
        print("")
        print("🔧 Para probar en la aplicación principal:")
        print("   1. Inicie el Sistema POS: python main.py")
        print("   2. En el módulo de inventario, presione F12 o use el botón de códigos")
        print("   3. Escanee productos con cámara web o ingrese códigos manualmente")
        print("")
        print("📖 Para más información:")
        print("   • Ejecute ./demo_barcode_scanner.py")
        print("   • Revise tests/test_barcode.py")
        print("   • Consulte la documentación en README.md")
        
    except ImportError as e:
        print(f"❌ Error importando módulos: {e}")
        print("💡 Asegúrese de ejecutar:")
        print("   • ./setup_barcode.sh (instalación)")
        print("   • source venv/bin/activate (activar virtual environment)")
        
    except Exception as e:
        print(f"❌ Error en demostración: {e}")


if __name__ == "__main__":
    main()