# Sistema de Punto de Venta (POS)

Un sistema completo de punto de venta desarrollado en Python con CustomTkinter para la interfaz gráfica.

## Características

### 🏢 Gestión de Inventario
- CRUD completo de productos
- Búsqueda y filtrado de productos
- Control de stock con alertas
- Gestión de categorías
- Códigos de barras

### 💻 Punto de Venta
- Interfaz intuitiva para ventas
- Carrito de compras dinámico
- Cálculo automático de IVA y totales
- Procesamiento rápido de transacciones
- Validación de stock en tiempo real

### 📊 Reportes y Métricas
- Dashboard principal con métricas clave
- Reportes financieros detallados
- Análisis de productos más vendidos
- Reportes personalizables por fechas
- Métricas de rendimiento en tiempo real

## Instalación

1. Clonar o descargar el proyecto
2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

## Uso

Ejecutar el sistema:
```bash
python main.py
```

## Estructura del Proyecto

```
pos_python/
├── main.py                    # Archivo principal de ejecución
├── requirements.txt           # Dependencias del proyecto
├── pos_system/              # Paquete principal
│   ├── models/              # Modelos de datos
│   │   └── entities.py      # Clases: Producto, Venta, DetalleVenta
│   ├── services/            # Lógica de negocio
│   │   ├── inventario.py    # Gestión de inventario
│   │   ├── ventas.py        # Sistema de ventas
│   │   └── reportes.py      # Generación de reportes
│   ├── ui/                  # Interfaz gráfica
│   │   └── main_window.py   # Ventana principal y componentes
│   └── data/                # Almacenamiento de datos (JSON)
└── README.md                # Documentación
```

## Datos de Prueba

Al iniciar por primera vez, el sistema crea automáticamente 10 productos de prueba en diferentes categorías para facilitar la demostración.

## Tecnologías

- **Python 3.7+**: Lenguaje principal
- **CustomTkinter**: Interfaz gráfica moderna
- **JSON**: Almacenamiento de datos
- **Tkinter**: Componentes adicionales de UI