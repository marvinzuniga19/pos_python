from typing import Dict, List, Optional
from datetime import date, datetime, timedelta
from .inventario import InventarioManager
from .ventas import VentasManager


class ReportesManager:
    def __init__(self, inventario_manager: InventarioManager, ventas_manager: VentasManager):
        self.inventario_manager = inventario_manager
        self.ventas_manager = ventas_manager

    def generar_reporte_completo(self, fecha_inicio: Optional[date] = None, 
                               fecha_fin: Optional[date] = None) -> Dict:
        if fecha_inicio is None:
            fecha_inicio = date.today() - timedelta(days=30)
        if fecha_fin is None:
            fecha_fin = date.today()

        reporte_inventario = self.inventario_manager.generar_reporte_inventario()
        reporte_ventas = self.ventas_manager.generar_reporte_ventas(fecha_inicio, fecha_fin)

        return {
            'fecha_generacion': datetime.now().isoformat(),
            'periodo': {
                'inicio': fecha_inicio.isoformat(),
                'fin': fecha_fin.isoformat()
            },
            'inventario': reporte_inventario,
            'ventas': reporte_ventas,
            'metricas_clave': self._calcular_metricas_clave(fecha_inicio, fecha_fin)
        }

    def _calcular_metricas_clave(self, fecha_inicio: date, fecha_fin: date) -> Dict:
        ventas = self.ventas_manager.obtener_ventas_por_fecha(fecha_inicio, fecha_fin)
        productos = self.inventario_manager.obtener_todos_los_productos()
        
        total_dias = (fecha_fin - fecha_inicio).days + 1
        
        if not ventas:
            return {
                'promedio_ventas_diarias': 0,
                'promedio_ingresos_diarios': 0,
                'ticket_promedio': 0,
                'productos_por_transaccion': 0,
                'tasa_conversion': 0,
                'rotacion_inventario': 0
            }

        productos_vendidos_total = sum(
            len(v.detalles) for v in ventas
        )
        
        valor_inventario = self.inventario_manager.obtener_valor_total_inventario()
        
        return {
            'promedio_ventas_diarias': len(ventas) / total_dias,
            'promedio_ingresos_diarios': sum(v.total for v in ventas) / total_dias,
            'ticket_promedio': sum(v.total for v in ventas) / len(ventas),
            'productos_por_transaccion': productos_vendidos_total / len(ventas),
            'tasa_conversion': len(productos) / max(len(ventas), 1),
            'rotacion_inventario': sum(v.total for v in ventas) / max(valor_inventario, 1)
        }

    def obtener_metricas_tiempo_real(self) -> Dict:
        hoy = date.today()
        ventas_hoy = self.ventas_manager.obtener_ventas_del_dia(hoy)
        ventas_semana = self.ventas_manager.obtener_ventas_de_la_semana()
        ventas_mes = self.ventas_manager.obtener_ventas_del_mes()

        productos_bajo_stock = self.inventario_manager.obtener_productos_bajo_stock()
        valor_inventario = self.inventario_manager.obtener_valor_total_inventario()

        return {
            'resumen_diario': {
                'ventas': len(ventas_hoy),
                'ingresos': sum(v.total for v in ventas_hoy),
                'productos_vendidos': sum(len(v.detalles) for v in ventas_hoy)
            },
            'resumen_semanal': {
                'ventas': len(ventas_semana),
                'ingresos': sum(v.total for v in ventas_semana),
                'productos_vendidos': sum(len(v.detalles) for v in ventas_semana)
            },
            'resumen_mensual': {
                'ventas': len(ventas_mes),
                'ingresos': sum(v.total for v in ventas_mes),
                'productos_vendidos': sum(len(v.detalles) for v in ventas_mes)
            },
            'inventario': {
                'valor_total': valor_inventario,
                'productos_bajo_stock': len(productos_bajo_stock),
                'total_productos': len(self.inventario_manager.obtener_todos_los_productos())
            }
        }

    def generar_reporte_productos(self) -> Dict:
        productos = self.inventario_manager.obtener_todos_los_productos()
        productos_mas_vendidos = self.ventas_manager.obtener_productos_mas_vendidos(10)
        
        productos_con_stock = [p for p in productos if p.stock > 0]
        productos_agotados = [p for p in productos if p.stock == 0]
        productos_bajo_stock = self.inventario_manager.obtener_productos_bajo_stock(5)

        categorias = {}
        for producto in productos:
            if producto.categoria not in categorias:
                categorias[producto.categoria] = {
                    'cantidad_productos': 0,
                    'valor_inventario': 0,
                    'stock_total': 0
                }
            
            categorias[producto.categoria]['cantidad_productos'] += 1
            categorias[producto.categoria]['valor_inventario'] += producto.precio * producto.stock
            categorias[producto.categoria]['stock_total'] += producto.stock

        return {
            'resumen': {
                'total_productos': len(productos),
                'con_stock': len(productos_con_stock),
                'agotados': len(productos_agotados),
                'bajo_stock': len(productos_bajo_stock)
            },
            'mas_vendidos': productos_mas_vendidos,
            'categorias': categorias,
            'agotados': [{'nombre': p.nombre, 'categoria': p.categoria} for p in productos_agotados],
            'bajo_stock': [
                {'nombre': p.nombre, 'stock': p.stock, 'categoria': p.categoria} 
                for p in productos_bajo_stock
            ]
        }

    def generar_reporte_financiero(self, fecha_inicio: Optional[date] = None, 
                                  fecha_fin: Optional[date] = None) -> Dict:
        if fecha_inicio is None:
            fecha_inicio = date.today().replace(day=1)
        if fecha_fin is None:
            fecha_fin = date.today()

        ventas = self.ventas_manager.obtener_ventas_por_fecha(fecha_inicio, fecha_fin)
        
        ingresos_totales = sum(v.total for v in ventas)
        subtotal_ventas = sum(v.subtotal for v in ventas)
        iva_total = sum(v.iva for v in ventas)
        
        ingresos_diarios = {}
        for venta in ventas:
            fecha = venta.fecha.date().isoformat()
            if fecha not in ingresos_diarios:
                ingresos_diarios[fecha] = 0
            ingresos_diarios[fecha] += venta.total

        valor_inventario = self.inventario_manager.obtener_valor_total_inventario()

        return {
            'periodo': {
                'inicio': fecha_inicio.isoformat(),
                'fin': fecha_fin.isoformat()
            },
            'ingresos': {
                'totales': ingresos_totales,
                'subtotal': subtotal_ventas,
                'iva': iva_total,
                'promedio_diario': ingresos_totales / ((fecha_fin - fecha_inicio).days + 1)
            },
            'transacciones': {
                'cantidad': len(ventas),
                'ticket_promedio': ingresos_totales / len(ventas) if ventas else 0,
                'subtotal_promedio': subtotal_ventas / len(ventas) if ventas else 0
            },
            'ingresos_diarios': ingresos_diarios,
            'valor_inventario_actual': valor_inventario,
            'roi': ingresos_totales / valor_inventario if valor_inventario > 0 else 0
        }