"""
Integration tests for complete POS workflows
Tests end-to-end scenarios including user creation, sales, invoices, and reports
"""
import pytest
import os
from datetime import date

from pos_system.services.auth import AuthManager
from pos_system.services.inventario_sql import InventarioManager
from pos_system.services.ventas_sql import VentasManager
from pos_system.services.invoice_generator import InvoiceGenerator
from pos_system.services.reportes import ReportesManager
from config.database import Usuario, Producto, Venta


@pytest.mark.integration
class TestCompleteWorkflow:
    """Integration tests for complete POS workflows"""
    
    def test_complete_sale_workflow(self, db_session, clean_test_files):
        """Test complete workflow: create user -> add products -> make sale -> generate invoice -> verify reports"""
        
        # 1. Create user and authenticate
        auth_manager = AuthManager()
        result = auth_manager.create_user(
            username="workflow_user",
            password="test123",
            email="workflow@test.com",
            rol="cajero",
            nombre_completo="Workflow Test User"
        )
        assert result is True
        
        user_data = auth_manager.authenticate_user("workflow_user", "test123")
        assert user_data is not None
        user = db_session.query(Usuario).filter(Usuario.username == "workflow_user").first()
        
        # 2. Add products to inventory
        inventario_manager = InventarioManager()
        
        producto1_id = inventario_manager.agregar_producto(
            nombre="Test Product 1",
            precio=100.00,
            stock=50,
            codigo_barras="1111111111111",
            categoria="Test Category",
            creado_por=user.id
        )
        
        producto2_id = inventario_manager.agregar_producto(
            nombre="Test Product 2",
            precio=200.00,
            stock=30,
            codigo_barras="2222222222222",
            categoria="Test Category",
            creado_por=user.id
        )
        
        assert producto1_id is not None
        assert producto2_id is not None
        
        # Verify products in database
        producto1 = db_session.query(Producto).filter(Producto.id == producto1_id).first()
        producto2 = db_session.query(Producto).filter(Producto.id == producto2_id).first()
        assert producto1.stock == 50
        assert producto2.stock == 30
        
        # 3. Create a sale
        ventas_manager = VentasManager()
        
        carrito = [
            {"producto_id": producto1_id, "cantidad": 5, "descuento": 0},
            {"producto_id": producto2_id, "cantidad": 2, "descuento": 10}  # 10% discount
        ]
        
        venta_id = ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=user.id,
            cliente="Integration Test Customer",
            forma_pago="tarjeta"
        )
        
        assert venta_id is not None
        
        # 4. Verify stock was reduced
        db_session.refresh(producto1)
        db_session.refresh(producto2)
        assert producto1.stock == 45  # 50 - 5
        assert producto2.stock == 28  # 30 - 2
        
        # 5. Verify sale details
        venta = db_session.query(Venta).filter(Venta.id == venta_id).first()
        assert venta is not None
        assert venta.cliente == "Integration Test Customer"
        assert venta.forma_pago == "tarjeta"
        assert len(venta.detalles) == 2
        
        # Verify IVA calculation (15%)
        expected_subtotal = (100.00 * 5) + (200.00 * 2 * 0.9)  # Second product has 10% discount
        expected_iva = expected_subtotal * 0.15
        assert abs(float(venta.subtotal) - expected_subtotal) < 0.01
        assert abs(float(venta.iva_monto) - expected_iva) < 0.01
        
        # 6. Generate invoice
        invoice_generator = InvoiceGenerator()
        pdf_path = invoice_generator.generate_invoice(
            venta_id=venta_id,
            save_path="./test_workflow_invoice.pdf"
        )
        
        assert pdf_path is not None
        assert os.path.exists(pdf_path)
        
        # 7. Verify sale appears in reports
        reportes_manager = ReportesManager(inventario_manager, ventas_manager)
        
        metricas = reportes_manager.obtener_metricas_tiempo_real()
        assert metricas['resumen_diario']['ventas'] > 0
        assert metricas['resumen_diario']['ingresos'] > 0
        
        # 8. Verify products appear in top selling
        productos_vendidos = ventas_manager.obtener_productos_mas_vendidos(limite=10)
        assert len(productos_vendidos) > 0
        
        # Cleanup
        if os.path.exists(pdf_path):
            os.remove(pdf_path)
    
    def test_sale_cancellation_workflow(self, db_session):
        """Test workflow: create sale -> cancel sale -> verify stock restored"""
        
        # Setup
        auth_manager = AuthManager()
        auth_manager.create_user(
            username="cancel_user",
            password="test123",
            email="cancel@test.com",
            rol="admin",
            nombre_completo="Cancel Test User"
        )
        user = db_session.query(Usuario).filter(Usuario.username == "cancel_user").first()
        
        inventario_manager = InventarioManager()
        producto_id = inventario_manager.agregar_producto(
            nombre="Cancel Test Product",
            precio=50.00,
            stock=100,
            codigo_barras="3333333333333",
            creado_por=user.id
        )
        
        producto = db_session.query(Producto).filter(Producto.id == producto_id).first()
        initial_stock = producto.stock
        
        # Create sale
        ventas_manager = VentasManager()
        carrito = [{"producto_id": producto_id, "cantidad": 10, "descuento": 0}]
        
        venta_id = ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=user.id
        )
        
        # Verify stock reduced
        db_session.refresh(producto)
        assert producto.stock == initial_stock - 10
        
        # Cancel sale
        ventas_manager.cancelar_venta(venta_id)
        
        # Verify stock restored
        db_session.refresh(producto)
        assert producto.stock == initial_stock
        
        # Verify sale status
        venta = db_session.query(Venta).filter(Venta.id == venta_id).first()
        assert venta.estado == "cancelada"
    
    def test_low_stock_alert_workflow(self, db_session):
        """Test workflow: create products -> sell until low stock -> verify alerts"""
        
        # Setup
        auth_manager = AuthManager()
        auth_manager.create_user(
            username="stock_user",
            password="test123",
            email="stock@test.com",
            rol="cajero",
            nombre_completo="Stock Test User"
        )
        user = db_session.query(Usuario).filter(Usuario.username == "stock_user").first()
        
        inventario_manager = InventarioManager()
        
        # Create product with low stock
        producto_id = inventario_manager.agregar_producto(
            nombre="Low Stock Product",
            precio=25.00,
            stock=15,
            codigo_barras="4444444444444",
            creado_por=user.id
        )
        
        # Sell to reduce stock
        ventas_manager = VentasManager()
        carrito = [{"producto_id": producto_id, "cantidad": 10, "descuento": 0}]
        
        ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=user.id
        )
        
        # Verify low stock alert
        productos_bajo_stock = inventario_manager.obtener_productos_bajo_stock(umbral=10)
        
        assert len(productos_bajo_stock) > 0
        assert any(p['id'] == producto_id for p in productos_bajo_stock)
        
        # Verify in reports
        reportes_manager = ReportesManager(inventario_manager, ventas_manager)
        reporte_productos = reportes_manager.generar_reporte_productos()
        
        assert reporte_productos['resumen']['bajo_stock'] > 0
    
    def test_multiple_sales_reporting_workflow(self, sample_user, sample_productos, db_session):
        """Test workflow: multiple sales -> generate comprehensive reports"""
        
        ventas_manager = VentasManager()
        inventario_manager = InventarioManager()
        
        # Create multiple sales
        for i in range(5):
            carrito = [
                {"producto_id": sample_productos[0].id, "cantidad": 1, "descuento": 0},
                {"producto_id": sample_productos[1].id, "cantidad": 2, "descuento": 0}
            ]
            
            ventas_manager.crear_venta(
                carrito=carrito,
                usuario_cajero_id=sample_user.id,
                cliente=f"Customer {i+1}",
                forma_pago="efectivo" if i % 2 == 0 else "tarjeta"
            )
        
        # Generate reports
        reportes_manager = ReportesManager(inventario_manager, ventas_manager)
        
        # Test complete report
        reporte_completo = reportes_manager.generar_reporte_completo()
        assert 'inventario' in reporte_completo
        assert 'ventas' in reporte_completo
        assert 'metricas_clave' in reporte_completo
        
        # Test financial report
        reporte_financiero = reportes_manager.generar_reporte_financiero()
        assert reporte_financiero['transacciones']['cantidad'] >= 5
        assert reporte_financiero['ingresos']['totales'] > 0
        
        # Test product report
        reporte_productos = reportes_manager.generar_reporte_productos()
        assert len(reporte_productos['mas_vendidos']) > 0
