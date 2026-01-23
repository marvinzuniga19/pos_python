#!/usr/bin/env python3
"""
Script de prueba para detección de escáneres USB/Infrarrojos
"""

import sys
import os
import time

# Agregar el directorio raíz al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_device_detection():
    """Probar detección de dispositivos"""
    try:
        from pos_system.services.input_device_service import input_device_service
        
        print("=== Sistema de Detección de Escáneres ===")
        print("1. Probando detección automática de dispositivos...")
        
        # Iniciar detección
        input_device_service.start_detection('auto')
        
        print("2. Esperando detección de dispositivos (10 segundos)...")
        print("   - Conecte su escáner USB/infrarrojo")
        print("   - O asegúrese de tener una cámara web conectada")
        print("   - El sistema detectará automáticamente")
        
        # Esperar detección
        time.sleep(10)
        
        # Mostrar dispositivos detectados
        devices = input_device_service.get_available_devices()
        print(f"\n3. Dispositivos detectados: {len(devices)}")
        
        for device in devices:
            print(f"   - {device.name} ({device.type}) - {device.status}")
            print(f"     ID: {device.device_id}")
            print(f"     Confianza: {device.confidence:.1%}")
        
        if len(devices) == 0:
            print("   ⚠️ No se detectaron dispositivos")
            print("   💡 Verifique que:")
            print("      - La cámara web esté conectada y funcionando")
            print("      - El escáner USB esté conectado")
            print("      - Los permisos del sistema sean correctos")
        
        print("\n4. Modos de escaneo disponibles:")
        print("   - auto: Detección automática (recomendado)")
        print("   - camera: Solo cámara web")
        print("   - keyboard: Solo escáneres USB/infrarrojos")
        
        # Probar escáner de teclado si está disponible
        keyboard_devices = [d for d in devices if d.type == 'keyboard_hid']
        if keyboard_devices:
            print("\n5. ✅ Escáner USB/Infrarrojo detectado")
            print("   Para probarlo:")
            print("   a. Use el escáner con un código de barras")
            print("   b. El sistema lo detectará automáticamente")
            
            # Probar modo específico
            print("\n6. Probando modo específico de escáner...")
            input_device_service.set_detection_mode('keyboard')
            print("   🔍 Modo de teclado activado (ESC para salir)")
            
            # Esperar entrada de prueba
            start_time = time.time()
            while time.time() - start_time < 15:
                time.sleep(0.5)
                devices = input_device_service.get_available_devices()
                if any(d.type == 'keyboard_hid' for d in devices):
                    print("   ✅ Escáner activo y detectando códigos")
                    break
        
        camera_devices = [d for d in devices if d.type == 'camera']
        if camera_devices:
            print("\n7. ✅ Cámara web detectada")
            print(f"   Dispositivo: {camera_devices[0].name}")
        
        # Detener detección
        input_device_service.stop_detection()
        print("\n8. ✅ Prueba completada")
        
        return len(devices) > 0
        
    except ImportError as e:
        print(f"❌ Error de importación: {e}")
        print("   💡 Instale pynput: pip install pynput==1.7.6")
        return False
    except Exception as e:
        print(f"❌ Error en la prueba: {e}")
        return False
    finally:
        try:
            input_device_service.stop_detection()
        except:
            pass

def test_keyboard_scanner():
    """Prueba específica para escáner de teclado"""
    try:
        from pos_system.services.input_device_service import input_device_service
        
        print("\n=== Prueba Específica de Escáner de Teclado ===")
        print("Apunte su escáner USB/Infrarrojo a un código de barras")
        print("El sistema detectará automáticamente los patrones de escaneo")
        print("Presione ESC para cancelar")
        
        return input_device_service.test_keyboard_scanner()
        
    except Exception as e:
        print(f"Error en prueba de escáner: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Sistema de Prueba de Escáneres POS")
    print("=====================================")
    
    # Prueba general
    success = test_device_detection()
    
    if success:
        print("\n¿Desea probar específicamente el escáner de teclado? (y/n): ", end="")
        try:
            choice = input().lower().strip()
            if choice == 'y':
                test_keyboard_scanner()
        except KeyboardInterrupt:
            print("\nPrueba cancelada")
    
    print("\n🎉 Para usar en el sistema principal:")
    print("1. El sistema detectará automáticamente el tipo de escáner")
    print("2. En modo auto, preferirá escáneres USB sobre cámara")
    print("3. Puede cambiar manualmente en la configuración del escáner")
    print("4. Los escáneres USB funcionan como entrada de teclado")