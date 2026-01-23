import pandas as pd
import xlsxwriter
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional
import os

from config.database import SessionLocal, Venta, DetalleVenta, Producto, Usuario
from pos_system.services.inventario import InventarioManager
from pos_system.services.ventas import VentasManager

class ExcelReportGenerator:
    def __init__(self):
        self.db = SessionLocal()
        self.output_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'reportes')
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_ventas_report(self, fecha_inicio: Optional[date] = None, 
                              fecha_fin: Optional[date] = None, 
                              filepath: Optional[str] = None) -> str:
        """Generar reporte completo de ventas en Excel"""
        
        if fecha_inicio is None:
            fecha_inicio = date.today().replace(day=1)
        if fecha_fin is None:
            fecha_fin = date.today()
        
        if filepath is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath = os.path.join(self.output_dir, f"Reporte_Ventas_{timestamp}.xlsx")
        
        # Obtener datos de ventas
        ventas_query = self.db.query(Venta).filter(
            Venta.fecha >= fecha_inicio,
            Venta.fecha <= fecha_fin,
            Venta.estado == 'completada'
        ).order_by(Venta.fecha.desc()).all()
        
        # Convertir a DataFrame para hoja de resumen
        resumen_data = []
        for venta in ventas_query:
            resumen_data.append({
                'ID Venta': str(venta.id)[:8],
                'Fecha': venta.fecha.strftime('%Y-%m-%d %H:%M'),
                'Cajero': venta.cajero.nombre_completo if venta.cajero else 'N/A',
                'Cliente': venta.cliente or 'Cliente general',
                'Subtotal': float(venta.subtotal),
                'IVA (15%)': float(venta.iva_monto),
                'Descuento': float(venta.descuento),
                'Total': float(venta.total),
                'Forma Pago': venta.forma_pago
            })
        
        df_resumen = pd.DataFrame(resumen_data)
        
        # Obtener detalles por producto
        detalles_data = []
        for venta in ventas_query:
            for detalle in venta.detalles:
                detalles_data.append({
                    'ID Venta': str(venta.id)[:8],
                    'Fecha': venta.fecha.strftime('%Y-%m-%d %H:%M'),
                    'Producto': detalle.producto.nombre,
                    'Categoría': detalle.producto.categoria or 'N/A',
                    'Cantidad': detalle.cantidad,
                    'Precio Unitario': float(detalle.precio_unitario),
                    'Descuento %': float(detalle.descuento_porcentaje),
                    'Subtotal': float(detalle.subtotal)
                })
        
        df_detalles = pd.DataFrame(detalles_data)
        
        # Crear archivo Excel con múltiples hojas
        with pd.ExcelWriter(filepath, engine='xlsxwriter') as writer:
            workbook = writer.book
            
            # Definir formatos
            formats = self._create_formats(workbook)
            
            # Hoja 1: Resumen de Ventas
            self._write_resumen_sheet(writer, df_resumen, formats, fecha_inicio, fecha_fin)
            
            # Hoja 2: Detalles por Producto
            self._write_detalles_sheet(writer, df_detalles, formats)
            
            # Hoja 3: Métricas y Estadísticas
            self._write_metrics_sheet(writer, ventas_query, formats, fecha_inicio, fecha_fin)
            
            # Hoja 4: Top Productos
            self._write_top_products_sheet(writer, detalles_data, formats)
        
        return filepath
    
    def generate_inventario_report(self, filepath: Optional[str] = None) -> str:
        """Generar reporte de inventario en Excel"""
        
        if filepath is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath = os.path.join(self.output_dir, f"Reporte_Inventario_{timestamp}.xlsx")
        
        # Obtener productos
        productos = self.db.query(Producto).filter(Producto.activo == True).all()
        
        # Datos principales
        productos_data = []
        bajo_stock = []
        agotados = []
        
        for producto in productos:
            productos_data.append({
                'ID': str(producto.id)[:8],
                'Nombre': producto.nombre,
                'Categoría': producto.categoria or 'Sin categoría',
                'Precio Venta': float(producto.precio),
                'Stock Actual': producto.stock,
                'Código Barras': producto.codigo_barras or 'N/A',
                'Descripción': producto.descripcion or '',
                'Valor Inventario': float(producto.precio * producto.stock),
                'Estado': 'Activo' if producto.stock > 0 else 'Agotado'
            })
            
            if producto.stock <= 5 and producto.stock > 0:
                bajo_stock.append({
                    'Producto': producto.nombre,
                    'Stock Actual': producto.stock,
                    'Categoría': producto.categoria or 'N/A'
                })
            
            if producto.stock == 0:
                agotados.append({
                    'Producto': producto.nombre,
                    'Categoría': producto.categoria or 'N/A'
                })
        
        df_productos = pd.DataFrame(productos_data)
        df_bajo_stock = pd.DataFrame(bajo_stock)
        df_agotados = pd.DataFrame(agotados)
        
        # Crear Excel
        with pd.ExcelWriter(filepath, engine='xlsxwriter') as writer:
            workbook = writer.book
            formats = self._create_formats(workbook)
            
            # Hoja 1: Catálogo Completo
            self._write_inventario_sheet(writer, df_productos, formats)
            
            # Hoja 2: Alertas de Stock
            self._write_alertas_sheet(writer, df_bajo_stock, df_agotados, formats)
            
            # Hoja 3: Resumen por Categoría
            self._write_categoria_sheet(writer, productos_data, formats)
        
        return filepath
    
    def _create_formats(self, workbook):
        """Crear formatos para celdas"""
        formats = {
            'header': workbook.add_format({
                'bold': True,
                'bg_color': '#2E86AB',
                'font_color': 'white',
                'border': 1,
                'border_color': 'white'
            }),
            'currency': workbook.add_format({
                'num_format': '$#,##0.00',
                'border': 1
            }),
            'number': workbook.add_format({
                'num_format': '#,##0',
                'border': 1
            }),
            'date': workbook.add_format({
                'num_format': 'YYYY-MM-DD HH:MM',
                'border': 1
            }),
            'percent': workbook.add_format({
                'num_format': '0.00%',
                'border': 1
            }),
            'alert': workbook.add_format({
                'bg_color': '#FF6B6B',
                'font_color': 'white',
                'border': 1
            }),
            'warning': workbook.add_format({
                'bg_color': '#FFE66D',
                'border': 1
            }),
            'total_row': workbook.add_format({
                'bold': True,
                'bg_color': '#4ECDC4',
                'border': 1
            }),
            'text': workbook.add_format({
                'border': 1
            })
        }
        return formats
    
    def _write_resumen_sheet(self, writer, df, formats, fecha_inicio, fecha_fin):
        """Escribir hoja de resumen de ventas"""
        df.to_excel(writer, sheet_name='Resumen Ventas', index=False)
        worksheet = writer.sheets['Resumen Ventas']
        
        # Aplicar formatos
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, formats['header'])
        
        # Ajustar anchos de columna
        worksheet.set_column('A:A', 12)  # ID Venta
        worksheet.set_column('B:B', 20)  # Fecha
        worksheet.set_column('C:C', 25)  # Cajero
        worksheet.set_column('D:D', 20)  # Cliente
        worksheet.set_column('E:H', 12)  # Montos
        worksheet.set_column('I:I', 15)  # Forma Pago
        
        # Agregar totales
        total_row = len(df) + 2
        worksheet.write(total_row, 4, 'TOTALES:', formats['total_row'])
        worksheet.write(total_row, 5, f'=SUM(F2:F{len(df)+1})', formats['total_row'])
        worksheet.write(total_row, 6, f'=SUM(G2:G{len(df)+1})', formats['total_row'])
        worksheet.write(total_row, 7, f'=SUM(H2:H{len(df)+1})', formats['total_row'])
        
        # Aplicar formato de moneda a columnas de montos
        worksheet.set_column('E:I', None, formats['currency'])
    
    def _write_detalles_sheet(self, writer, df, formats):
        """Escribir hoja de detalles por producto"""
        df.to_excel(writer, sheet_name='Detalles Productos', index=False)
        worksheet = writer.sheets['Detalles Productos']
        
        # Formatos
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, formats['header'])
        
        # Ajustes de columna
        worksheet.set_column('A:A', 12)
        worksheet.set_column('B:B', 20)
        worksheet.set_column('C:C', 30)
        worksheet.set_column('D:D', 15)
        worksheet.set_column('E:E', 10)
        worksheet.set_column('F:F', 12)
        worksheet.set_column('G:H', 12)
        worksheet.set_column('I:I', 12)
        
        # Formato de moneda
        worksheet.set_column('F:I', None, formats['currency'])
    
    def _write_metrics_sheet(self, writer, ventas, formats, fecha_inicio, fecha_fin):
        """Escribir hoja de métricas y estadísticas"""
        worksheet = writer.book.add_worksheet('Métricas')
        
        # Calcular métricas
        total_ventas = len(ventas)
        total_ingresos = sum(float(v.total) for v in ventas)
        ticket_promedio = total_ingresos / total_ventas if total_ventas > 0 else 0
        total_iva = sum(float(v.iva_monto) for v in ventas)
        dias_periodo = (fecha_fin - fecha_inicio).days + 1
        promedio_diario = total_ingresos / dias_periodo
        
        # Escribir métricas
        metrics_data = [
            ['PERÍODO DEL REPORT', f'{fecha_inicio.strftime("%Y-%m-%d")} al {fecha_fin.strftime("%Y-%m-%d")}'],
            ['', ''],
            ['Total de Transacciones', total_ventas],
            ['Ingresos Totales', total_ingresos],
            ['IVA Recaudado (15%)', total_iva],
            ['Ticket Promedio', ticket_promedio],
            ['Promedio Diario', promedio_diario],
            ['Días del Período', dias_periodo]
        ]
        
        row = 0
        for label, value in metrics_data:
            worksheet.write(row, 0, label, formats['total_row'])
            if isinstance(value, (int, float)):
                worksheet.write(row, 1, value, formats['currency'])
            else:
                worksheet.write(row, 1, value, formats['text'])
            row += 1
        
        # Ajustes de columna
        worksheet.set_column('A:A', 25)
        worksheet.set_column('B:B', 20)
    
    def _write_top_products_sheet(self, writer, detalles_data, formats):
        """Escribir hoja de productos más vendidos"""
        # Agrupar por producto
        productos_ventas = {}
        for detalle in detalles_data:
            producto = detalle['Producto']
            if producto not in productos_ventas:
                productos_ventas[producto] = {
                    'cantidad_total': 0,
                    'ventas_totales': 0,
                    'categoria': detalle['Categoría']
                }
            productos_ventas[producto]['cantidad_total'] += detalle['Cantidad']
            productos_ventas[producto]['ventas_totales'] += detalle['Subtotal']
        
        # Ordenar y tomar top 10
        top_productos = sorted(productos_ventas.items(), 
                              key=lambda x: x[1]['cantidad_total'], 
                              reverse=True)[:10]
        
        # Crear DataFrame
        top_data = []
        for i, (producto, datos) in enumerate(top_productos, 1):
            top_data.append({
                'Rank': i,
                'Producto': producto,
                'Categoría': datos['categoria'],
                'Unidades Vendidas': datos['cantidad_total'],
                'Ingresos Generados': datos['ventas_totales']
            })
        
        df_top = pd.DataFrame(top_data)
        df_top.to_excel(writer, sheet_name='Top Productos', index=False)
        
        worksheet = writer.sheets['Top Productos']
        
        # Formatos
        for col_num, value in enumerate(df_top.columns.values):
            worksheet.write(0, col_num, value, formats['header'])
        
        # Ajustes
        worksheet.set_column('A:A', 8)
        worksheet.set_column('B:B', 35)
        worksheet.set_column('C:C', 15)
        worksheet.set_column('D:D', 15)
        worksheet.set_column('E:E', 15)
        
        worksheet.set_column('D:E', None, formats['number'])
        worksheet.set_column('E:E', None, formats['currency'])
    
    def _write_inventario_sheet(self, writer, df, formats):
        """Escribir hoja de inventario completo"""
        df.to_excel(writer, sheet_name='Catálogo Productos', index=False)
        worksheet = writer.sheets['Catálogo Productos']
        
        # Formatos
        for col_num, value in enumerate(df.columns.values):
            worksheet.write(0, col_num, value, formats['header'])
        
        # Ajustes
        worksheet.set_column('A:A', 12)
        worksheet.set_column('B:B', 35)
        worksheet.set_column('C:C', 15)
        worksheet.set_column('D:D', 12)
        worksheet.set_column('E:E', 10)
        worksheet.set_column('F:F', 15)
        worksheet.set_column('G:G', 40)
        worksheet.set_column('H:H', 15)
        worksheet.set_column('I:I', 12)
        
        # Formatos de moneda
        worksheet.set_column('D:D', None, formats['currency'])
        worksheet.set_column('H:H', None, formats['currency'])
    
    def _write_alertas_sheet(self, writer, df_bajo_stock, df_agotados, formats):
        """Escribir hoja de alertas de stock"""
        worksheet = writer.book.add_worksheet('Alertas Stock')
        
        row = 0
        
        # Productos Bajo Stock
        if not df_bajo_stock.empty:
            worksheet.write(row, 0, 'PRODUCTOS CON BAJO STOCK (≤5 unidades)', formats['header'])
            row += 1
            
            df_bajo_stock.to_excel(writer, sheet_name='Alertas Stock', 
                                  startrow=row, index=False)
            row += len(df_bajo_stock) + 2
        
        # Productos Agotados
        if not df_agotados.empty:
            worksheet.write(row, 0, 'PRODUCTOS AGOTADOS', formats['alert'])
            row += 1
            
            df_agotados.to_excel(writer, sheet_name='Alertas Stock', 
                                startrow=row, index=False)
        
        # Ajustes
        worksheet.set_column('A:A', 30)
        worksheet.set_column('B:B', 15)
        worksheet.set_column('C:C', 15)
    
    def _write_categoria_sheet(self, writer, productos_data, formats):
        """Escribir resumen por categoría"""
        # Agrupar por categoría
        categorias = {}
        for producto in productos_data:
            cat = producto['Categoría']
            if cat not in categorias:
                categorias[cat] = {
                    'cantidad': 0,
                    'valor_total': 0
                }
            categorias[cat]['cantidad'] += 1
            categorias[cat]['valor_total'] += producto['Valor Inventario']
        
        # Crear DataFrame
        cat_data = []
        for categoria, datos in categorias.items():
            cat_data.append({
                'Categoría': categoria,
                'Cantidad Productos': datos['cantidad'],
                'Valor Inventario': datos['valor_total']
            })
        
        df_cat = pd.DataFrame(cat_data)
        df_cat.to_excel(writer, sheet_name='Resumen Categorías', index=False)
        
        worksheet = writer.sheets['Resumen Categorías']
        
        # Formatos
        for col_num, value in enumerate(df_cat.columns.values):
            worksheet.write(0, col_num, value, formats['header'])
        
        # Ajustes
        worksheet.set_column('A:A', 20)
        worksheet.set_column('B:B', 15)
        worksheet.set_column('C:C', 15)
        
        worksheet.set_column('C:C', None, formats['currency'])

# Instancia global
excel_generator = ExcelReportGenerator()