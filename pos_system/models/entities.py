from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4


class Producto:
    def __init__(self, nombre: str, precio: float, stock: int, 
                 codigo_barras: str = "", descripcion: str = "", 
                 categoria: str = "", id: Optional[str] = None):
        self.id = id or str(uuid4())
        self.nombre = nombre
        self.precio = precio
        self.stock = stock
        self.codigo_barras = codigo_barras
        self.descripcion = descripcion
        self.categoria = categoria
        self.fecha_creacion = datetime.now()
        self.fecha_actualizacion = datetime.now()

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'nombre': self.nombre,
            'precio': self.precio,
            'stock': self.stock,
            'codigo_barras': self.codigo_barras,
            'descripcion': self.descripcion,
            'categoria': self.categoria,
            'fecha_creacion': self.fecha_creacion.isoformat(),
            'fecha_actualizacion': self.fecha_actualizacion.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Producto':
        producto = cls(
            nombre=data['nombre'],
            precio=data['precio'],
            stock=data['stock'],
            codigo_barras=data.get('codigo_barras', ''),
            descripcion=data.get('descripcion', ''),
            categoria=data.get('categoria', ''),
            id=data.get('id')
        )
        producto.fecha_creacion = datetime.fromisoformat(data['fecha_creacion'])
        producto.fecha_actualizacion = datetime.fromisoformat(data['fecha_actualizacion'])
        return producto

    def actualizar_stock(self, cantidad: int) -> bool:
        if self.stock + cantidad >= 0:
            self.stock += cantidad
            self.fecha_actualizacion = datetime.now()
            return True
        return False

    def __str__(self) -> str:
        return f"{self.nombre} - ${self.precio:.2f} (Stock: {self.stock})"


class DetalleVenta:
    def __init__(self, producto: Producto, cantidad: int, 
                 precio_unitario: Optional[float] = None, descuento: float = 0.0):
        self.producto = producto
        self.cantidad = cantidad
        self.precio_unitario = precio_unitario or producto.precio
        self.descuento = descuento

    @property
    def subtotal(self) -> float:
        return (self.precio_unitario * self.cantidad) * (1 - self.descuento / 100)

    def to_dict(self) -> Dict:
        return {
            'producto_id': self.producto.id,
            'producto_nombre': self.producto.nombre,
            'cantidad': self.cantidad,
            'precio_unitario': self.precio_unitario,
            'descuento': self.descuento,
            'subtotal': self.subtotal
        }

    def __str__(self) -> str:
        return f"{self.producto.nombre} x{self.cantidad} = ${self.subtotal:.2f}"


class Venta:
    def __init__(self, detalles: List[DetalleVenta], id: Optional[str] = None):
        self.id = id or str(uuid4())
        self.detalles = detalles
        self.fecha = datetime.now()
        self.subtotal = self._calcular_subtotal()
        self.iva = self.subtotal * 0.15  # Cambiado a 15%
        self.total = self.subtotal + self.iva

    def _calcular_subtotal(self) -> float:
        return sum(detalle.subtotal for detalle in self.detalles)

    def agregar_detalle(self, detalle: DetalleVenta):
        self.detalles.append(detalle)
        self.subtotal = self._calcular_subtotal()
        self.iva = self.subtotal * 0.15  # Cambiado a 15%
        self.total = self.subtotal + self.iva

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'fecha': self.fecha.isoformat(),
            'detalles': [detalle.to_dict() for detalle in self.detalles],
            'subtotal': self.subtotal,
            'iva': self.iva,
            'total': self.total
        }

    @classmethod
    def from_dict(cls, data: Dict, productos: Dict[str, Producto]) -> 'Venta':
        detalles = []
        for detalle_data in data['detalles']:
            producto = productos[detalle_data['producto_id']]
            detalle = DetalleVenta(
                producto=producto,
                cantidad=detalle_data['cantidad'],
                precio_unitario=detalle_data['precio_unitario'],
                descuento=detalle_data['descuento']
            )
            detalles.append(detalle)
        
        venta = cls(detalles=detalles, id=data['id'])
        venta.fecha = datetime.fromisoformat(data['fecha'])
        venta.subtotal = data['subtotal']
        venta.iva = data['iva']
        venta.total = data['total']
        return venta

    def __str__(self) -> str:
        return f"Venta #{self.id[:8]} - Total: ${self.total:.2f} - {self.fecha.strftime('%Y-%m-%d %H:%M')}"