import json
import os
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date, timedelta
from ..models.entities import Venta, DetalleVenta, Producto


class VentasManager:
    def __init__(self, data_file: Optional[str] = None):
        self.data_file = data_file or os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'ventas.json')
        self.ventas: Dict[str, Venta] = {}
        self._cargar_datos()

    def _cargar_datos(self):
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    from .inventario import InventarioManager
                    inv_manager = InventarioManager()
                    
                    for venta_data in data:
                        venta = Venta.from_dict(venta_data, inv_manager.productos)
                        self.ventas[venta.id] = venta
            except (json.JSONDecodeError, KeyError):
                pass

    def _guardar_datos(self):
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump([venta.to_dict() for venta in self.ventas.values()], 
                     f, ensure_ascii=False, indent=2)

    def crear_venta(self, carrito: List[Tuple[Producto, int, float]], 
                   inventario_manager) -> Optional[Venta]:
        detalles = []
        
        for producto, cantidad, descuento in carrito:
            if producto.stock < cantidad:
                raise ValueError(f"Stock insuficiente para {producto.nombre}. Disponible: {producto.stock}, Solicitado: {cantidad}")
            
            detalle = DetalleVenta(producto, cantidad, descuento=descuento)
            detalles.append(detalle)
        
        venta = Venta(detalles)
        
        for producto, cantidad, _ in carrito:
            if not inventario_manager.actualizar_stock(producto.id, -cantidad):
                raise ValueError(f"No se pudo actualizar el stock del producto {producto.nombre}")
        
        self.ventas[venta.id] = venta
        self._guardar_datos()
        
        return venta

    def obtener_venta(self, venta_id: str) -> Optional[Venta]:
        return self.ventas.get(venta_id)

    def obtener_todas_las_ventas(self) -> List[Venta]:
        return list(self.ventas.values())

    def obtener_ventas_por_fecha(self, fecha_inicio: date, fecha_fin: date) -> List[Venta]:
        ventas_filtradas = []
        for venta in self.ventas.values():
            if fecha_inicio <= venta.fecha.date() <= fecha_fin:
                ventas_filtradas.append(venta)
        return ventas_filtradas

    def obtener_ventas_del_dia(self, fecha: Optional[date] = None) -> List[Venta]:
        if fecha is None:
            fecha = date.today()
        return self.obtener_ventas_por_fecha(fecha, fecha)

    def obtener_ventas_de_la_semana(self) -> List[Venta]:
        hoy = date.today()
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        return self.obtener_ventas_por_fecha(inicio_semana, hoy)

    def obtener_ventas_del_mes(self) -> List[Venta]:
        hoy = date.today()
        inicio_mes = date(hoy.year, hoy.month, 1)
        return self.obtener_ventas_por_fecha(inicio_mes, hoy)

    def cancelar_venta(self, venta_id: str, inventario_manager) -> bool:
        venta = self.ventas.get(venta_id)
        if not venta:
            return False

        for detalle in venta.detalles:
            if not inventario_manager.actualizar_stock(detalle.producto.id, detalle.cantidad):
                return False

        del self.ventas[venta_id]
        self._guardar_datos()
        return True

    def calcular_total_ventas_periodo(self, fecha_inicio: date, fecha_fin: date) -> float:
        ventas = self.obtener_ventas_por_fecha(fecha_inicio, fecha_fin)
        return sum(venta.total for venta in ventas)

    def obtener_productos_mas_vendidos(self, limite: int = 10) -> List[Tuple[str, int, float]]:
        productos_vendidos = {}
        
        for venta in self.ventas.values():
            for detalle in venta.detalles:
                producto_id = detalle.producto.id
                if producto_id not in productos_vendidos:
                    productos_vendidos[producto_id] = {
                        'nombre': detalle.producto.nombre,
                        'cantidad': 0,
                        'total': 0.0
                    }
                
                productos_vendidos[producto_id]['cantidad'] += detalle.cantidad
                productos_vendidos[producto_id]['total'] += detalle.subtotal
        
        productos_ordenados = sorted(
            productos_vendidos.items(),
            key=lambda x: x[1]['cantidad'],
            reverse=True
        )
        
        return [
            (data['nombre'], data['cantidad'], data['total'])
            for _, data in productos_ordenados[:limite]
        ]

    def obtener_metricas_diarias(self, dias: int = 30) -> Dict:
        hoy = date.today()
        metricas = {}
        
        for i in range(dias):
            fecha = hoy - timedelta(days=i)
            ventas_dia = self.obtener_ventas_por_fecha(fecha, fecha)
            
            metricas[fecha.isoformat()] = {
                'cantidad_ventas': len(ventas_dia),
                'total_ventas': sum(v.total for v in ventas_dia),
                'promedio_venta': sum(v.total for v in ventas_dia) / len(ventas_dia) if ventas_dia else 0,
                'productos_vendidos': sum(len(v.detalles) for v in ventas_dia)
            }
        
        return metricas

    def generar_reporte_ventas(self, fecha_inicio: Optional[date] = None, fecha_fin: Optional[date] = None) -> Dict:
        if fecha_inicio is None:
            fecha_inicio = date.today() - timedelta(days=30)
        if fecha_fin is None:
            fecha_fin = date.today()
            
        ventas = self.obtener_ventas_por_fecha(fecha_inicio, fecha_fin)
        
        reporte = {
            'periodo': {
                'inicio': fecha_inicio.isoformat(),
                'fin': fecha_fin.isoformat()
            },
            'resumen': {
                'total_ventas': len(ventas),
                'total_ingresos': sum(v.total for v in ventas),
                'promedio_venta': sum(v.total for v in ventas) / len(ventas) if ventas else 0,
                'total_iva': sum(v.iva for v in ventas),
                'total_subtotal': sum(v.subtotal for v in ventas)
            },
            'productos_mas_vendidos': self.obtener_productos_mas_vendidos(5),
            'ventas_por_dia': {}
        }
        
        for venta in ventas:
            fecha_venta = venta.fecha.date().isoformat()
            if fecha_venta not in reporte['ventas_por_dia']:
                reporte['ventas_por_dia'][fecha_venta] = {
                    'cantidad': 0,
                    'total': 0.0
                }
            reporte['ventas_por_dia'][fecha_venta]['cantidad'] += 1
            reporte['ventas_por_dia'][fecha_venta]['total'] += venta.total
        
        return reporte