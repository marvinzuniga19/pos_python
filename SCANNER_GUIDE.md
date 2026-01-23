# Guía de Instalación y Uso de Escáneres Doble Modo

## 🎯 Resumen

El sistema POS ahora soporta **dos tipos de escáneres**:
- **📷 Cámara Web**: Escaneo visual con OpenCV y pyzbar
- **⌨️ Escáner USB/Infrarrojo**: Lectores dedicados que se comportan como teclado

## 🔧 Instalación

### 1. Instalar nuevas dependencias
```bash
# Activar entorno virtual
source venv/bin/activate

# Instalar dependencia para detección de dispositivos
pip install pynput==1.7.6

# O actualizar todas las dependencias
pip install -r requirements.txt
```

### 2. Permisos del sistema

#### Linux/Mac:
```bash
# Para detección de teclado (puede requerir sudo)
sudo python -m pip install pynput==1.7.6
```

#### Windows:
- Ejecutar como administrador si hay problemas de permisos
- Asegurar que el antivirus no bloquee la detección de teclado

## 📋 Tipos de Escáneres Soportados

### 📷 Escáner de Cámara Web
- **Requisitos**: Cámara web conectada
- **Formatos**: EAN-13, EAN-8, UPC-A, Code 128, Code 39, QR, DataMatrix
- **Ventajas**: 
  - Vista previa en tiempo real
  - Detecta múltiples formatos incluyendo QR
  - No requiere hardware adicional
- **Desventajas**: 
  - Requiere buena iluminación
  - Puede ser más lento
  - Falsos positivos posibles

### ⌨️ Escáner USB/Infrarrojo
- **Requisitos**: Escáner dedicado conectado por USB
- **Formatos**: Principalmente códigos de barras 1D (EAN, UPC, Code 128, etc.)
- **Ventajas**:
  - ✅ Muy rápido y preciso
  - ✅ Funciona en cualquier iluminación
  - ✅ Sin falsos positivos
  - ✅ Ideal para uso comercial intensivo
- **Desventajas**:
  - ❌ No muestra vista previa
  - ❌ Generalmente solo soporta códigos 1D
  - ❌ Requiere hardware específico

## 🚀 Modos de Operación

### 1. Modo Automático (Recomendado)
```python
# El sistema detecta automáticamente el mejor dispositivo disponible
barcode_service.set_scan_mode('auto')
```

**Comportamiento:**
- 🔍 Detecta dispositivos disponibles al iniciar
- ⭐ Prefiere escáneres USB sobre cámara
- 🔄 Cambia automáticamente si se conecta/desconecta un dispositivo

### 2. Modo Cámara
```python
# Fuerza uso exclusivo de cámara web
barcode_service.set_scan_mode('camera')
```

### 3. Modo Teclado
```python
# Fuerza uso exclusivo de escáner USB/Infrarrojo
barcode_service.set_scan_mode('keyboard')
```

## 🧪 Prueba de Dispositivos

### Ejecutar script de prueba:
```bash
source venv/bin/activate
python test_scanner_devices.py
```

### Prueba manual:
```python
from pos_system.services.input_device_service import input_device_service

# Iniciar detección
input_device_service.start_detection('auto')

# Esperar dispositivos
time.sleep(5)

# Ver dispositivos detectados
devices = input_device_service.get_available_devices()
for device in devices:
    print(f"{device.name} - {device.type} - {device.status}")

# Detener detección
input_device_service.stop_detection()
```

## 🎮 Uso en la Aplicación

### 1. Desde la interfaz gráfica:
1. Presionar **F12** o hacer clic en **📷 Códigos**
2. Seleccionar modo de escaneo en el desplegable:
   - `auto`: Detección automática
   - `camera`: Solo cámara
   - `keyboard`: Solo escáner USB
3. El sistema mostrará el estado del dispositivo detectado
4. Iniciar escaneo

### 2. Configuración automática:
- El sistema inicia en modo `auto`
- Detecta dispositivos al arrancar
- Selecciona automáticamente el mejor dispositivo

## 📊 Compatibilidad

### ✅ Probado y Funcional:
- **Cámaras Web**: USB, integradas
- **Escáneres USB**: Simuladores de teclado HID
- **Formatos**: EAN-13, EAN-8, UPC-A, UPC-E, Code 128, Code 39

### ⚠️ Consideraciones:
- Los escáneres USB deben ser del tipo "Keyboard Wedge" (simulan teclado)
- Escáneres seriales o con drivers especiales requieren configuración adicional
- En Linux, puede requerir configuración de udev para dispositivos USB

## 🔧 Resolución de Problemas

### Problema: "No se detecta escáner USB"
**Soluciones:**
1. Verificar que el escáner simule teclado (Keyboard Wedge)
2. Probar en otro puerto USB
3. Revisar si el escáner tiene modo de emulación diferente
4. Ejecutar como administrador

### Problema: "Cámara no funciona"
**Soluciones:**
1. Verificar que la cámara no esté en uso por otra aplicación
2. Probar diferente índice de cámara (0, 1, 2...)
3. Actualizar drivers de la cámara
4. Revisar permisos de cámara en el sistema

### Problema: "Permiso denegado" (pynput)
**Linux:**
```bash
# Agregar usuario a grupo input
sudo usermod -a -G input $USER
# O ejecutar con sudo
sudo python test_scanner_devices.py
```

**Mac:**
```bash
# Dar permisos de accesibilidad en Preferencias del Sistema > Seguridad y Privacidad
```

## 📈 Ventajas del Sistema Dual

### Para Uso Comercial:
- **Flexibilidad**: Puede usar diferentes tipos de escáner según la necesidad
- **Redundancia**: Si un método falla, puede usar el otro
- **Adaptabilidad**: Funciona con el hardware disponible
- **Escalabilidad**: Fácil de agregar nuevos tipos de escáner

### Para Desarrollo:
- **Modular**: Cada tipo de escáner es un módulo independiente
- **Extensible**: Fácil agregar nuevos tipos de escáner
- **Robusto**: Manejo de errores y desconexiones
- **Configurable**: Permite personalización por usuario

## 🎯 Recomendaciones

### Para Retail/Negocios:
1. **Escáner USB principal** para velocidad y precisión
2. **Cámara como respaldo** para QR codes y dispositivos móviles
3. **Modo auto** para flexibilidad máxima

### Para Eventos/Móvil:
1. **Cámara principal** por portabilidad
2. **Escáner USB** opcional para registradoras fijas

### Para Desarrollo/Pruebas:
1. **Cámara** más fácil de probar sin hardware adicional
2. **Modo auto** para detectar automáticamente el hardware disponible