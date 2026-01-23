# 🚨 Solución de Problemas de Instalación (Pandas)

## ❌ Error Común: "metadata-generation-failed" con pandas

Este error ocurre cuando pip no puede compilar pandas en tu sistema.

## 🔧 Soluciones por Sistema

### **Opción 1: Instalación Rápida (Recomendado)**

```bash
# Usar script optimizado
chmod +x install_quick.sh
./install_quick.sh
```

### **Opción 2: Instalación Manual por Pasos**

```bash
# Activar entorno virtual
source venv/bin/activate

# Actualizar pip
python -m pip install --upgrade pip setuptools wheel

# 1. Instalar dependencias de compilación
sudo apt-get install python3-dev build-essential  # Ubuntu/Debian
# o
sudo yum install python3-devel gcc gcc-c++     # CentOS/RHEL
# o  
brew install python3 gcc                          # macOS

# 2. Instalar numpy primero
pip install numpy==1.24.3

# 3. Instalar pandas con método alternativo
pip install pandas==2.1.4 --no-build-isolation
```

### **Opción 3: Sin Pandas (Función Básica)**

El sistema funciona **sin pandas** para escaneo dual:

```bash
# Usar requirements alternativo
pip install -r requirements_alternative.txt

# O instalar manualmente las dependencias esenciales:
pip install customtkinter opencv-python pyzbar pynput
```

## 🎯 ¿Qué funciona sin Pandas?

✅ **Funciona perfectamente:**
- 📷 Cámara web para escaneo visual
- ⌨️ Escáneres USB/infrarrojos  
- 🔍 Detección automática de dispositivos
- 🎮 Interfaz gráfica completa
- 🛒 Punto de venta
- 📦 Gestión de inventario
- 👤 Autenticación de usuarios
- 🧾 Generación de facturas PDF

❌ **Limitaciones temporales:**
- 📊 Reportes complejos en Excel
- 📈 Análisis avanzado de ventas
- 📋 Exportaciones de datos complejas

## 🔄 Probar Sistema Dual sin Pandas

```bash
# 1. Instalación básica
source venv/bin/activate
pip install customtkinter opencv-python pyzbar pynput python-dotenv sqlalchemy bcrypt

# 2. Iniciar sistema
python main.py

# 3. Probar escáneres
python test_scanner_devices.py
```

## 🛠️ Si Todo Falla - Modo Mínimo

```bash
# Instalación ultra mínima para escaneo dual
pip install customtkinter==5.2.2
pip install opencv-python==4.8.1.78  
pip install pyzbar==0.1.9
pip install pynput==1.7.6
pip install Pillow==10.1.0
pip install numpy==1.24.3
```

## 📊 Recuperar Pandas Después

Una vez que el sistema dual funcione, puede intentar instalar pandas:

```bash
# Método 1: Con wheels precompilados
pip install --only-binary=all pandas==2.1.4

# Método 2: Desde repositorio alternativo
pip install -f https://pypi.org/simple/ pandas==2.1.4

# Método 3: Sin aislamiento de build
pip install pandas==2.1.4 --no-build-isolation

# Método 4: Forzar versión específica
pip install pandas==2.0.3
```

## 🎯 Verificación

### Probar solo escáneres:
```python
# Probar detección sin iniciar sistema completo
python test_scanner_devices.py
```

### Probar sistema mínimo:
```python
# Iniciar sistema con solo funciones de escaneo
python -c "
from pos_system.services.input_device_service import input_device_service
from pos_system.services.barcode_reader import BarcodeReaderService

print('✅ Sistema dual funcional sin pandas')
print('Escáneres detectados:', len(input_device_service.get_available_devices()))
"
```

## 🆘 Ayuda Adicional

### Si pynput falla:
```bash
# Linux: necesita permisos de input
sudo usermod -a -G input $USER
# Y cerrar/reabrir sesión

# O ejecutar como sudo (no recomendado para producción)
sudo python test_scanner_devices.py
```

### Si OpenCV falla:
```bash
# Ubuntu/Debian
sudo apt-get install libgl1-mesa-glx libglib2.0-0

# CentOS/RHEL  
sudo yum install mesa-libGL glib2

# macOS (usar Homebrew)
brew install opencv
```

## 💡 Recomendación Final

**Para prueba inmediata del escáner dual:**

1. **Usar `./install_quick.sh`** - Instala lo esencial
2. **Probar con `python test_scanner_devices.py`** - Verifica escáneres
3. **Iniciar con `python main.py`** - Sistema funcional
4. **Luego intentar pandas** si necesita reportes complejos

El escáner dual funciona perfectamente sin pandas y puede agregar pandas después para funcionalidad adicional.