# Sistema de Punto de Venta v3.0 - Con Códigos de Barras 📷

Un sistema completo de punto de venta desarrollado en Python con **CustomTkinter**, **SQLite** y **soporte completo de códigos de barras** mediante cámara y entrada manual.

## ✨ **Características Principales**

### 🎯 **Sistema Completo de Ventas**

- ✅ **Interfaz moderna** con CustomTkinter (modo oscuro)
- ✅ **Gestión de ventas** con carrito de compras
- ✅ **Múltiples formas de pago** (Efectivo, Tarjeta, Transferencia)
- ✅ **Cálculo automático de IVA** (15%)
- ✅ **Dashboard con métricas** en tiempo real
- ✅ **Reportes y estadísticas** exportables a Excel

### 📷 **Sistema de Códigos de Barras**

- ✅ **Escaneo con cámara** usando OpenCV y pyzbar
- ✅ **Entrada manual** de códigos de barras
- ✅ **Soporte múltiples formatos**: EAN-13, UPC-A, Code128, QR
- ✅ **Detección automática** de dispositivos de entrada
- ✅ **Generación de códigos QR** para productos
- ✅ **Búsqueda instantánea** por código de barras
- ✅ **Estadísticas de escaneo** y rendimiento

### 📦 **Gestión de Inventario CRUD Completa**

- ✅ **Agregar productos** con código de barras
- ✅ **Editar productos** existentes
- ✅ **Eliminar productos** con confirmación
- ✅ **Búsqueda por código** de barras o nombre
- ✅ **Categorización** de productos
- ✅ **Control de stock** en tiempo real
- ✅ **Alertas de stock bajo**

### 🧾 **Sistema de Facturación PDF**

- ✅ **Generación automática** de facturas en PDF
- ✅ **Formato profesional** con ReportLab
- ✅ **Numeración consecutiva** automática
- ✅ **Desglose de IVA** y descuentos
- ✅ **Información completa** del cliente
- ✅ **Guardado automático** en carpeta `facturas/`

### 🔐 **Sistema de Autenticación**

- ✅ **Login seguro** con bcrypt
- ✅ **Tokens JWT** para sesiones
- ✅ **Roles de usuario** (Admin, Vendedor)
- ✅ **Gestión de permisos**
- ✅ **Cierre de sesión** seguro

### 📊 **Reportes y Análisis**

- ✅ **Ventas por período** (día, semana, mes)
- ✅ **Productos más vendidos**
- ✅ **Exportación a Excel** con pandas
- ✅ **Gráficos y estadísticas**
- ✅ **Métricas del dashboard**

## 🚀 **Instalación Rápida**

### **Opción 1: Instalación Automática (Recomendada)**

```bash
# Clonar el repositorio
git clone https://github.com/tuusuario/pos_python.git
cd pos_python

# Ejecutar instalador automático
chmod +x install.sh
./install.sh

# Iniciar la aplicación
./start.sh
```

### **Opción 2: Instalación Manual**

```bash
# Crear entorno virtual
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt

# Iniciar la aplicación
python main.py
```

## 📁 **Estructura del Proyecto**

```
pos_python/
├── 📁 pos_system/
│   ├── 📁 models/              # Modelos de datos (SQLAlchemy)
│   │   ├── producto.py
│   │   ├── venta.py
│   │   └── usuario.py
│   ├── 📁 services/            # Lógica de negocio
│   │   ├── auth.py             # Autenticación y seguridad
│   │   ├── inventario_sql.py  # Gestión de inventario
│   │   ├── ventas_sql.py       # Gestión de ventas
│   │   ├── reportes.py         # Generación de reportes
│   │   ├── invoice_generator.py # Generación de facturas PDF
│   │   ├── barcode_reader.py   # Lector de códigos de barras
│   │   ├── inventario_barcode.py # Integración inventario-barcode
│   │   └── input_device_service.py # Detección de dispositivos
│   ├── 📁 ui/                  # Interfaz de usuario
│   │   ├── main_window.py      # Ventana principal
│   │   ├── login_window.py     # Ventana de login
│   │   ├── invoice_dialog.py   # Diálogo de facturación
│   │   ├── barcode_scanner.py  # Escáner de códigos
│   │   ├── inventario_barcode_frame.py # Frame de inventario
│   │   └── progress_dialog.py  # Diálogos de progreso
│   ├── 📁 utils/               # Utilidades
│   ├── config.py               # Configuración general
│   ├── validation.py           # Validaciones
│   └── logging_config.py       # Configuración de logs
├── 📁 config/                  # Configuración de base de datos
│   ├── database.py
│   └── settings.py
├── 📁 tests/                   # Tests unitarios
│   ├── test_inventario.py
│   ├── test_ventas.py
│   ├── test_auth.py
│   └── test_barcode.py
├── 📁 facturas/                # Facturas generadas (PDF)
├── main.py                     # Punto de entrada
├── requirements.txt            # Dependencias
├── install.sh                  # Script de instalación
├── pytest.ini                  # Configuración de tests
└── README.md                   # Este archivo
```

## 📦 **Dependencias Principales**

```txt
# UI Moderna
customtkinter==5.2.2

# Base de Datos
sqlalchemy==2.0.25
alembic==1.13.1

# Autenticación y Seguridad
bcrypt==4.1.2
PyJWT==2.8.0
python-dotenv==1.0.1

# Reportes y Excel
pandas>=2.0.0,<2.3.0
xlsxwriter==3.1.9
openpyxl==3.1.2

# Generación de PDFs
reportlab==4.0.8

# Códigos de Barras
opencv-python==4.8.1.78
pyzbar==0.1.9
Pillow==10.1.0
qrcode[pil]==7.4.2
pynput==1.7.6

# Testing
pytest==7.4.3
pytest-cov==4.1.0
pytest-asyncio==0.21.1
pytest-mock==3.12.0
```

## 🎮 **Uso del Sistema**

### **1. Inicio de Sesión**

```
Usuario por defecto: admin
Contraseña por defecto: admin123
```

### **2. Gestión de Inventario**

#### **Agregar Producto**

1. Ir a **"📦 Inventario"**
2. Hacer clic en **"📷 Escanear"** o ingresar código manualmente
3. Completar formulario (nombre, precio, stock, categoría)
4. Hacer clic en **"💾 Guardar"**

#### **Editar Producto**

1. Seleccionar producto de la lista
2. Modificar campos en el formulario
3. Hacer clic en **"💾 Guardar"**

#### **Eliminar Producto**

1. Seleccionar producto de la lista
2. Hacer clic en **"🗑️ Eliminar"**
3. Confirmar eliminación

### **3. Realizar Venta**

1. Ir a **"💰 Ventas"**
2. Escanear productos con **F12** o buscar manualmente
3. Ajustar cantidades si es necesario
4. Seleccionar forma de pago
5. Hacer clic en **"Procesar Venta"**
6. Opcionalmente, generar factura PDF

### **4. Escaneo de Códigos de Barras**

#### **Con Cámara**

1. Presionar **F12** en cualquier momento
2. Apuntar código de barras a la cámara
3. El sistema detecta y procesa automáticamente

#### **Entrada Manual**

1. Usar el campo de entrada manual
2. Escribir o pegar el código
3. Presionar **Enter**

### **5. Generar Facturas**

1. Ir a **"🧾 Facturas"**
2. Seleccionar venta de la lista
3. Hacer clic en **"🧾 Generar Factura"**
4. Elegir ubicación y nombre del archivo
5. El PDF se genera y abre automáticamente

### **6. Ver Reportes**

1. Ir a **"📊 Reportes"**
2. Seleccionar período (día, semana, mes)
3. Ver métricas y gráficos
4. Exportar a Excel si es necesario

## ⌨️ **Atajos de Teclado**

| Atajo      | Acción                             |
| ---------- | ---------------------------------- |
| **F12**    | Abrir escáner de códigos de barras |
| **Ctrl+N** | Nueva venta                        |
| **Ctrl+S** | Guardar                            |
| **Escape** | Cerrar diálogo actual              |
| **Enter**  | Buscar código (en campo manual)    |

## 🧪 **Testing**

El proyecto incluye tests completos con pytest:

```bash
# Ejecutar todos los tests
pytest

# Ejecutar con cobertura
pytest --cov=pos_system

# Ejecutar tests específicos
pytest tests/test_inventario.py
pytest tests/test_barcode.py

# Ver reporte de cobertura HTML
pytest --cov=pos_system --cov-report=html
```

## 🔧 **Configuración**

### **Variables de Entorno (.env)**

```env
# Base de datos
DATABASE_URL=sqlite:///pos_system.db

# JWT
JWT_SECRET_KEY=tu_clave_secreta_aqui
JWT_ALGORITHM=HS256

# IVA
IVA_PORCENTAJE=0.15

# Empresa (para facturas)
EMPRESA_NOMBRE=Sistema POS v3.0
EMPRESA_DIRECCION=Calle Principal #123
EMPRESA_TELEFONO=(505) 1234-5678
EMPRESA_EMAIL=info@empresa.com
EMPRESA_NIT=123.456.789-0
```

### **Configuración de Códigos de Barras**

El sistema soporta los siguientes formatos:

- **EAN-13**: Productos comerciales estándar
- **UPC-A**: Productos norteamericanos
- **Code128**: Códigos alfanuméricos
- **QR Code**: Códigos QR personalizados

## 📊 **Características del Dashboard**

- **Ventas del Día**: Total de ventas en el día actual
- **Productos Vendidos**: Cantidad de productos vendidos
- **Ticket Promedio**: Promedio de venta por transacción
- **Gráfico de Ventas**: Tendencia de ventas por período
- **Top Productos**: Productos más vendidos
- **Alertas de Stock**: Productos con stock bajo

## 🛡️ **Seguridad**

- ✅ **Contraseñas hasheadas** con bcrypt
- ✅ **Tokens JWT** para sesiones
- ✅ **Validación de entrada** en todos los formularios
- ✅ **Control de acceso** por roles
- ✅ **Logs de auditoría** de operaciones críticas
- ✅ **Base de datos local** (sin exposición a internet)

## 🚨 **Requisitos del Sistema**

### **Mínimos**

- **Python**: 3.7 o superior
- **RAM**: 4GB
- **Disco**: 500MB libres
- **Cámara**: Opcional (para escaneo de códigos)

### **Recomendados**

- **Python**: 3.9 o superior
- **RAM**: 8GB
- **Disco**: 2GB libres
- **Cámara**: 720p o superior
- **Sistema Operativo**: Linux, macOS, Windows 10+

## 📝 **Notas Importantes**

1. **Primera Ejecución**: El sistema crea automáticamente la base de datos y un usuario admin
2. **Cámara**: Si no se detecta cámara, el escaneo visual no estará disponible (entrada manual sí)
3. **Facturas**: Se guardan en la carpeta `facturas/` en el directorio del proyecto
4. **Backups**: Se recomienda hacer backup regular de `pos_system.db`
5. **Logs**: Los logs se guardan en `pos_system/logs/`

## 🐛 **Solución de Problemas**

### **Error: No se puede importar customtkinter**

```bash
pip install customtkinter==5.2.2
```

### **Error: No se detecta la cámara**

```bash
# Verificar permisos de cámara
# En Linux, agregar usuario al grupo video:
sudo usermod -a -G video $USER
```

### **Error: No se pueden leer códigos de barras**

```bash
# Reinstalar dependencias de códigos
pip install --force-reinstall opencv-python pyzbar
```

### **Error: Pandas no compatible**

```bash
# Usar versión alternativa de pandas
pip install pandas==2.0.3
```

## 🤝 **Contribuciones**

Las contribuciones son bienvenidas. Por favor:

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 **Licencia**

Este proyecto está bajo la Licencia MIT. Ver archivo `LICENSE` para más detalles.

## 👨‍💻 **Autor**

**Marvin Zúñiga**

- GitHub: [@marvinzuniga19](https://github.com/marvinzuniga19)

## 🎯 **Roadmap**

### **v3.1 (Próximo)**

- [ ] Soporte para múltiples cámaras
- [ ] Impresión directa de facturas
- [ ] Modo offline completo
- [ ] Sincronización en la nube (opcional)

### **v3.2 (Futuro)**

- [ ] App móvil complementaria
- [ ] Integración con pasarelas de pago
- [ ] Facturación electrónica (CFDI)
- [ ] Multi-tienda

---

## 🎉 **Ready for Production**

El Sistema POS v3.0 está listo para producción con:

✅ **Interfaz moderna y profesional** con CustomTkinter  
✅ **Sistema completo de códigos de barras** con cámara  
✅ **CRUD completo de inventario** con validaciones  
✅ **Facturación PDF profesional** integrada  
✅ **Autenticación segura** con JWT y bcrypt  
✅ **Reportes exportables** a Excel  
✅ **Tests completos** con alta cobertura  
✅ **Documentación completa** y ejemplos

**¡El sistema POS más completo y moderno en Python!** 🚀📷📦
