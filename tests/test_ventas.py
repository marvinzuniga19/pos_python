"""
Unit tests for Sales Service
Tests sale creation, IVA calculation, discounts, and queries
"""
import pytest
from datetime import date, timedelta
from decimal import Decimal

from pos_system.services.ventas_sql import VentasManager
from pos_system.exceptions import VentaNoEncontradaError, StockInsuficienteError
from config.database import Venta, DetalleVenta, Producto


@pytest.mark.unit
@pytest.mark.ventas
class TestVentasManager:
    """Test suite for VentasManager"""
    
    def test_crear_venta_success(self, ventas_manager, sample_productos, sample_cajero, db_session):
        """Test successful sale creation"""
        carrito = [
            {"producto_id": sample_productos[0].id, "cantidad": 2, "descuento": 0},
            {"producto_id": sample_productos[1].id, "cantidad": 1, "descuento": 0}
        ]
        
        venta_id = ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=sample_cajero.id,
            cliente="Test Cliente",
            forma_pago="efectivo"
        )
        
        assert venta_id is not None
        
        # Verify sale in database
        venta = db_session.query(Venta).filter(Venta.id == venta_id).first()
        assert venta is not None
        assert venta.cliente == "Test Cliente"
        assert venta.forma_pago == "efectivo"
        assert len(venta.detalles) == 2
    
    def test_crear_venta_iva_calculation(self, ventas_manager, sample_productos, sample_cajero, db_session):
        """Test IVA (15%) calculation in sale"""
        carrito = [
            {"producto_id": sample_productos[0].id, "cantidad": 1, "descuento": 0}
        ]
        
        venta_id = ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=sample_cajero.id
        )
        
        venta = db_session.query(Venta).filter(Venta.id == venta_id).first()
        
        # Verify IVA is 15%
        expected_iva = float(venta.subtotal) * 0.15
        assert abs(float(venta.iva_monto) - expected_iva) < 0.01
        assert float(venta.iva_porcentaje) == 15.00
    
    def test_crear_venta_with_discount(self, ventas_manager, sample_productos, sample_cajero, db_session):
        """Test sale creation with product discount"""
        carrito = [
            {"producto_id": sample_productos[0].id, "cantidad": 1, "descuento": 10}  # 10% discount
        ]
        
        venta_id = ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=sample_cajero.id
        )
        
        venta = db_session.query(Venta).filter(Venta.id == venta_id).first()
        detalle = venta.detalles[0]
        
        # Verify discount applied
        precio_original = float(sample_productos[0].precio)
        precio_con_descuento = precio_original * 0.9  # 10% off
        assert abs(float(detalle.subtotal) - precio_con_descuento) < 0.01
    
    def test_crear_venta_stock_reduction(self, ventas_manager, sample_productos, sample_cajero, db_session):
        """Test stock reduction after sale"""
        producto = sample_productos[0]
        stock_inicial = producto.stock
        cantidad_vendida = 5
        
        carrito = [
            {"producto_id": producto.id, "cantidad": cantidad_vendida, "descuento": 0}
        ]
        
        ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=sample_cajero.id
        )
        
        # Verify stock reduced
        db_session.refresh(producto)
        assert producto.stock == stock_inicial - cantidad_vendida
    
    def test_crear_venta_insufficient_stock(self, ventas_manager, sample_productos, sample_cajero):
        """Test sale creation with insufficient stock"""
        producto = sample_productos[0]
        
        carrito = [
            {"producto_id": producto.id, "cantidad": producto.stock + 100, "descuento": 0}
        ]
        
        with pytest.raises(StockInsuficienteError):
            ventas_manager.crear_venta(
                carrito=carrito,
                usuario_cajero_id=sample_cajero.id
            )
    
    def test_obtener_venta_success(self, ventas_manager, sample_venta):
        """Test getting sale by ID"""
        venta = ventas_manager.obtener_venta(sample_venta.id)
        
        assert venta is not None
        assert venta['id'] == sample_venta.id
        assert venta['cliente'] == sample_venta.cliente
        assert len(venta['detalles']) > 0
    
    def test_obtener_venta_not_found(self, ventas_manager):
        """Test getting non-existent sale"""
        with pytest.raises(VentaNoEncontradaError):
            ventas_manager.obtener_venta("nonexistent-id")
    
    def test_buscar_ventas_by_cliente(self, ventas_manager, sample_venta):
        """Test searching sales by customer name"""
        result = ventas_manager.buscar_ventas(cliente="Cliente de Prueba")
        
        assert result['total'] > 0
        assert any(v['cliente'] == "Cliente de Prueba" for v in result['ventas'])
    
    def test_buscar_ventas_by_forma_pago(self, ventas_manager, sample_venta):
        """Test searching sales by payment method"""
        result = ventas_manager.buscar_ventas(forma_pago="efectivo")
        
        assert result['total'] > 0
        assert all(v['forma_pago'] == "efectivo" for v in result['ventas'])
    
    def test_buscar_ventas_by_date_range(self, ventas_manager, sample_venta):
        """Test searching sales by date range"""
        today = date.today()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        
        result = ventas_manager.buscar_ventas(
            fecha_inicio=yesterday,
            fecha_fin=tomorrow
        )
        
        assert result['total'] > 0
    
    def test_obtener_ventas_del_dia(self, ventas_manager, sample_venta):
        """Test getting today's sales"""
        ventas = ventas_manager.obtener_ventas_del_dia()
        
        assert len(ventas) > 0
        assert any(v['id'] == sample_venta.id for v in ventas)
    
    def test_cancelar_venta_success(self, ventas_manager, sample_productos, sample_cajero, db_session):
        """Test sale cancellation and stock restoration"""
        # Create a sale
        producto = sample_productos[0]
        stock_inicial = producto.stock
        cantidad_vendida = 5
        
        carrito = [
            {"producto_id": producto.id, "cantidad": cantidad_vendida, "descuento": 0}
        ]
        
        venta_id = ventas_manager.crear_venta(
            carrito=carrito,
            usuario_cajero_id=sample_cajero.id
        )
        
        # Verify stock reduced
        db_session.refresh(producto)
        assert producto.stock == stock_inicial - cantidad_vendida
        
        # Cancel sale
        ventas_manager.cancelar_venta(venta_id)
        
        # Verify stock restored
        db_session.refresh(producto)
        assert producto.stock == stock_inicial
        
        # Verify sale status
        venta = db_session.query(Venta).filter(Venta.id == venta_id).first()
        assert venta.estado == "cancelada"
    
    def test_obtener_productos_mas_vendidos(self, ventas_manager, sample_venta):
        """Test getting top selling products"""
        productos = ventas_manager.obtener_productos_mas_vendidos(limite=5)
        
        assert len(productos) > 0
        assert 'producto_nombre' in productos[0]
        assert 'total_vendido' in productos[0]
        assert 'cantidad_total' in productos[0]
    
    def test_obtener_metricas_diarias(self, ventas_manager, sample_venta):
        """Test getting daily sales metrics"""
        metricas = ventas_manager.obtener_metricas_diarias(dias=7)
        
        assert len(metricas) > 0
        assert 'fecha' in metricas[0]
        assert 'total_ventas' in metricas[0]
        assert 'cantidad_ventas' in metricas[0]
    
    def test_generar_reporte_ventas(self, ventas_manager, sample_venta):
        """Test generating sales report"""
        today = date.today()
        yesterday = today - timedelta(days=1)
        
        reporte = ventas_manager.generar_reporte_ventas(
            fecha_inicio=yesterday,
            fecha_fin=today
        )
        
        assert 'total_ventas' in reporte
        assert 'cantidad_ventas' in reporte
        assert 'promedio_venta' in reporte
        assert 'productos_mas_vendidos' in reporte
        assert 'ventas_por_forma_pago' in reporte
