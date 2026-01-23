from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from datetime import datetime
import os
from typing import Dict, List, Optional

from config.database import SessionLocal, Venta, DetalleVenta, Usuario

class InvoiceGenerator:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
        self.output_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'facturas')
        os.makedirs(self.output_dir, exist_ok=True)
    
    def setup_custom_styles(self):
        """Configurar estilos personalizados para la factura"""
        self.styles.add(ParagraphStyle(
            name='InvoiceTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=colors.darkblue
        ))
        
        self.styles.add(ParagraphStyle(
            name='HeaderInfo',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=10,
            alignment=TA_LEFT
        ))
        
        self.styles.add(ParagraphStyle(
            name='InvoiceNumber',
            parent=self.styles['Heading2'],
            fontSize=14,
            spaceAfter=20,
            alignment=TA_RIGHT,
            textColor=colors.black
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomerInfo',
            parent=self.styles['Normal'],
            fontSize=11,
            spaceAfter=10,
            alignment=TA_LEFT
        ))
        
        self.styles.add(ParagraphStyle(
            name='FooterNote',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceBefore=20,
            alignment=TA_CENTER,
            textColor=colors.gray
        ))
    
    def generate_invoice(self, venta_id: str, save_path: Optional[str] = None) -> str:
        """Generar factura PDF para una venta"""
        db = SessionLocal()
        
        try:
            # Obtener datos de la venta
            venta = db.query(Venta).filter(Venta.id == venta_id).first()
            if not venta:
                raise ValueError(f"Venta con ID {venta_id} no encontrada")
            
            # Obtener detalles de la venta
            detalles = db.query(DetalleVenta).filter(DetalleVenta.venta_id == venta_id).all()
            
            # Generar PDF
            if save_path is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                save_path = os.path.join(self.output_dir, f'factura_{venta.id[:8]}_{timestamp}.pdf')
            
            self._create_invoice_pdf(venta, detalles, save_path)
            
            return save_path
            
        except Exception as e:
            raise Exception(f"Error generando factura: {str(e)}")
        finally:
            db.close()
    
    def _create_invoice_pdf(self, venta: Venta, detalles: List[DetalleVenta], save_path: str):
        """Crear el documento PDF de la factura"""
        doc = SimpleDocTemplate(save_path, pagesize=A4)
        story = []
        
        # Título de la factura
        story.append(Paragraph("FACTURA DE VENTA", self.styles['InvoiceTitle']))
        story.append(Spacer(1, 0.2*inch))
        
        # Encabezado con información de la empresa y factura
        header_data = self._get_header_data(venta)
        header_table = Table(header_data, colWidths=[3*inch, 2*inch])
        header_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 0.2*inch))
        
        # Información del cliente
        customer_info = [
            [Paragraph("<b>Cliente:</b>", self.styles['CustomerInfo']), 
             Paragraph(venta.cliente or "Cliente general", self.styles['CustomerInfo'])],
            [Paragraph("<b>Fecha:</b>", self.styles['CustomerInfo']), 
             Paragraph(venta.fecha.strftime('%d/%m/%Y %H:%M:%S'), self.styles['CustomerInfo'])],
            [Paragraph("<b>Forma de Pago:</b>", self.styles['CustomerInfo']), 
             Paragraph(venta.forma_pago.title(), self.styles['CustomerInfo'])]
        ]
        
        customer_table = Table(customer_info, colWidths=[1.5*inch, 2*inch])
        customer_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(customer_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Título de la tabla de productos
        story.append(Paragraph("Detalle de Productos", self.styles['Heading2']))
        story.append(Spacer(1, 0.1*inch))
        
        # Tabla de productos
        headers = ['Código', 'Producto', 'Cantidad', 'P. Unitario', 'Descuento', 'Subtotal']
        table_data = [headers]
        
        for detalle in detalles:
            row = [
                str(detalle.producto_id)[:8],
                detalle.producto.nombre,
                str(detalle.cantidad),
                f"${float(detalle.precio_unitario):.2f}",
                f"{float(detalle.descuento_porcentaje):.1f}%" if detalle.descuento_porcentaje > 0 else "-",
                f"${float(detalle.subtotal):.2f}"
            ]
            table_data.append(row)
        
        # Crear tabla de productos
        products_table = Table(table_data, colWidths=[0.8*inch, 2.5*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.8*inch])
        
        # Estilo de la tabla
        table_style = [
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ]
        
        # Alinear columnas específicas a la derecha
        for col in [2, 3, 5]:  # Cantidad, Precio, Subtotal
            table_style.append(('ALIGN', (col, 1), (col, -1), 'RIGHT'))
        for col in [1]:  # Producto
            table_style.append(('ALIGN', (col, 1), (col, -1), 'LEFT'))
        
        products_table.setStyle(TableStyle(table_style))
        story.append(products_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Resumen de totales
        summary_data = [
            ['Subtotal:', f"${float(venta.subtotal):.2f}"],
            ['IVA (15%):', f"${float(venta.iva_monto):.2f}"],
            ['Descuento:', f"${float(venta.descuento):.2f}"],
            ['TOTAL:', f"${float(venta.total):.2f}"]
        ]
        
        summary_table = Table(summary_data, colWidths=[2*inch, 1.5*inch])
        summary_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (2, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTNAME', (3, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (3, 0), (-1, -1), 14),
            ('TEXTCOLOR', (3, 0), (-1, -1), colors.darkblue),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 0.5*inch))
        
        # Nota al pie
        footer_text = (
            "Gracias por su compra.<br/>"
            "Esta es una factura generada automáticamente.<br/>"
            "Para cualquier consulta, conserve este documento."
        )
        story.append(Paragraph(footer_text, self.styles['FooterNote']))
        
        # Construir PDF
        doc.build(story)
    
    def _get_header_data(self, venta: Venta) -> List[List[str]]:
        """Obtener datos para el encabezado de la factura"""
        company_info = [
            [Paragraph("<b>Sistema POS v2.0</b>", self.styles['HeaderInfo']), ""],
            ["", Paragraph(f"<b>Factura N°:</b>", self.styles['InvoiceNumber'])],
            ["", Paragraph(f"FAC-{venta.id[:8].upper()}", self.styles['InvoiceNumber'])],
            ["", ""],
            [Paragraph("Dirección: Calle Principal #123", self.styles['HeaderInfo']), ""],
            [Paragraph("Teléfono: (505) 1234-5678", self.styles['HeaderInfo']), ""],
            [Paragraph("Email: info@empresa.com", self.styles['HeaderInfo']), ""],
            [Paragraph("NIT: 123.456.789-0", self.styles['HeaderInfo']), ""]
        ]
        
        return company_info
    
    def get_recent_sales_for_invoicing(self, limit: int = 10) -> List[Dict]:
        """Obtener ventas recientes para generar facturas"""
        db = SessionLocal()
        
        try:
            ventas = db.query(Venta).order_by(Venta.fecha.desc()).limit(limit).all()
            
            sales_data = []
            for venta in ventas:
                sales_data.append({
                    'id': str(venta.id),
                    'fecha': venta.fecha.strftime('%d/%m/%Y %H:%M'),
                    'cliente': venta.cliente or 'Cliente general',
                    'total': float(venta.total),
                    'estado': venta.estado,
                    'cajero': venta.cajero.nombre_completo if venta.cajero else 'N/A'
                })
            
            return sales_data
            
        finally:
            db.close()

# Instancia global
invoice_generator = InvoiceGenerator()