import json
import os
from typing import Dict, List, Optional
from ..models.entities import Producto


class InventarioManager:
    def __init__(self, data_file: Optional[str] = None):
        self.data_file = data_file or os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'productos.json')
        self.productos: Dict[str, Producto] = {}
        self._cargar_datos()

    def _cargar_datos(self):
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for producto_data in data:
                        producto = Producto.from_dict(producto_data)
                        self.productos[producto.id] = producto
            except (json.JSONDecodeError, KeyError):
                pass

    def _guardar_datos(self):
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump([producto.to_dict() for producto in self.productos.values()], 
                     f, ensure_ascii=False, indent=2)

    def agregar_producto(self, nombre: str, precio: float, stock: int, 
                        codigo_barras: str = "", descripcion: str = "", 
                        categoria: str = "") -> Producto:
        producto = Producto(
            nombre=nombre,
            precio=precio,
            stock=stock,
            codigo_barras=codigo_barras,
            descripcion=descripcion,
            categoria=categoria
        )
        self.productos[producto.id] = producto
        self._guardar_datos()
        return producto

    def obtener_producto(self, producto_id: str) -> Optional[Producto]:
        return self.productos.get(producto_id)

    def obtener_producto_por_codigo_barras(self, codigo_barras: str) -> Optional[Producto]:
        for producto in self.productos.values():
            if producto.codigo_barras == codigo_barras:
                return producto
        return None

    def buscar_productos(self, termino: str = "", categoria: str = "") -> List[Producto]:
        resultados = []
        termino_lower = termino.lower()
        
        for producto in self.productos.values():
            if termino and termino_lower not in producto.nombre.lower():
                continue
            if categoria and categoria != producto.categoria:
                continue
            resultados.append(producto)
        
        return resultados

    def actualizar_producto(self, producto_id: str, **kwargs) -> bool:
        producto = self.productos.get(producto_id)
        if not producto:
            return False

        for key, value in kwargs.items():
            if hasattr(producto, key):
                setattr(producto, key, value)
        
        producto.fecha_actualizacion = producto.fecha_actualizacion
        self._guardar_datos()
        return True

    def eliminar_producto(self, producto_id: str) -> bool:
        if producto_id in self.productos:
            del self.productos[producto_id]
            self._guardar_datos()
            return True
        return False

    def actualizar_stock(self, producto_id: str, cantidad: int) -> bool:
        producto = self.productos.get(producto_id)
        if producto and producto.actualizar_stock(cantidad):
            self._guardar_datos()
            return True
        return False

    def obtener_todos_los_productos(self) -> List[Producto]:
        return list(self.productos.values())

    def obtener_categorias(self) -> List[str]:
        categorias = set()
        for producto in self.productos.values():
            if producto.categoria:
                categorias.add(producto.categoria)
        return sorted(list(categorias))

    def obtener_productos_bajo_stock(self, umbral: int = 10) -> List[Producto]:
        return [p for p in self.productos.values() if p.stock <= umbral]

    def obtener_valor_total_inventario(self) -> float:
        return sum(producto.precio * producto.stock for producto in self.productos.values())

    def generar_reporte_inventario(self) -> Dict:
        productos = self.obtener_todos_los_productos()
        categorias = self.obtener_categorias()
        
        reporte = {
            'total_productos': len(productos),
            'total_categorias': len(categorias),
            'valor_total_inventario': self.obtener_valor_total_inventario(),
            'productos_bajo_stock': len(self.obtener_productos_bajo_stock()),
            'productos_por_categoria': {},
            'categorias': categorias
        }
        
        for categoria in categorias:
            productos_cat = [p for p in productos if p.categoria == categoria]
            reporte['productos_por_categoria'][categoria] = {
                'cantidad': len(productos_cat),
                'valor_total': sum(p.precio * p.stock for p in productos_cat)
            }
        
        return reporte