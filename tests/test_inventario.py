"""
Unit tests for Inventory Service
Tests product CRUD, stock management, search, and categories
"""
import pytest
from decimal import Decimal

from pos_system.services.inventario_sql import InventarioManager
from pos_system.exceptions import ProductoNoEncontradoError, StockInsuficienteError
from config.database import Producto


@pytest.mark.unit
@pytest.mark.inventario
class TestInventarioManager:
    """Test suite for InventarioManager"""
    
    def test_agregar_producto_success(self, inventario_manager, sample_user, db_session):
        """Test successful product creation"""
        producto_id = inventario_manager.agregar_producto(
            nombre="Nuevo Producto",
            precio=50.00,
            stock=100,
            codigo_barras="1234567890123",
            descripcion="Producto de prueba",
            categoria="Test",
            creado_por=sample_user.id
        )
        
        assert producto_id is not None
        
        # Verify product in database
        producto = db_session.query(Producto).filter(Producto.id == producto_id).first()
        assert producto is not None
        assert producto.nombre == "Nuevo Producto"
        assert float(producto.precio) == 50.00
        assert producto.stock == 100
        assert producto.codigo_barras == "1234567890123"
        assert producto.categoria == "Test"
    
    def test_agregar_producto_duplicate_barcode(self, inventario_manager, sample_productos, sample_user):
        """Test product creation with duplicate barcode"""
        with pytest.raises(Exception):  # Should raise validation error
            inventario_manager.agregar_producto(
                nombre="Duplicate Barcode Product",
                precio=30.00,
                stock=50,
                codigo_barras=sample_productos[0].codigo_barras,  # Duplicate
                creado_por=sample_user.id
            )
    
    def test_obtener_producto_success(self, inventario_manager, sample_productos):
        """Test getting product by ID"""
        producto = inventario_manager.obtener_producto(sample_productos[0].id)
        
        assert producto is not None
        assert producto['nombre'] == sample_productos[0].nombre
        assert float(producto['precio']) == float(sample_productos[0].precio)
    
    def test_obtener_producto_not_found(self, inventario_manager):
        """Test getting non-existent product"""
        with pytest.raises(ProductoNoEncontradoError):
            inventario_manager.obtener_producto("nonexistent-id")
    
    def test_obtener_producto_por_codigo_barras_success(self, inventario_manager, sample_productos):
        """Test getting product by barcode"""
        producto = inventario_manager.obtener_producto_por_codigo_barras(
            sample_productos[0].codigo_barras
        )
        
        assert producto is not None
        assert producto['nombre'] == sample_productos[0].nombre
        assert producto['codigo_barras'] == sample_productos[0].codigo_barras
    
    def test_obtener_producto_por_codigo_barras_not_found(self, inventario_manager):
        """Test getting product by non-existent barcode"""
        with pytest.raises(ProductoNoEncontradoError):
            inventario_manager.obtener_producto_por_codigo_barras("9999999999999")
    
    def test_buscar_productos_by_name(self, inventario_manager, sample_productos):
        """Test searching products by name"""
        result = inventario_manager.buscar_productos(termino="Coca")
        
        assert result['total'] > 0
        assert len(result['productos']) > 0
        assert any("Coca" in p['nombre'] for p in result['productos'])
    
    def test_buscar_productos_by_category(self, inventario_manager, sample_productos):
        """Test searching products by category"""
        result = inventario_manager.buscar_productos(categoria="Bebidas")
        
        assert result['total'] > 0
        assert all(p['categoria'] == "Bebidas" for p in result['productos'])
    
    def test_buscar_productos_pagination(self, inventario_manager, sample_productos):
        """Test product search pagination"""
        # Get first page
        page1 = inventario_manager.buscar_productos(termino="", page=1, per_page=2)
        
        assert page1['total'] == len(sample_productos)
        assert len(page1['productos']) == 2
        assert page1['pagina'] == 1
        assert page1['total_paginas'] >= 2
    
    def test_actualizar_producto_success(self, inventario_manager, sample_productos, db_session):
        """Test updating product information"""
        producto_id = sample_productos[0].id
        
        inventario_manager.actualizar_producto(
            producto_id,
            nombre="Coca Cola 600ml",
            precio=18.00
        )
        
        # Verify update
        producto = db_session.query(Producto).filter(Producto.id == producto_id).first()
        assert producto.nombre == "Coca Cola 600ml"
        assert float(producto.precio) == 18.00
    
    def test_actualizar_producto_not_found(self, inventario_manager):
        """Test updating non-existent product"""
        with pytest.raises(ProductoNoEncontradoError):
            inventario_manager.actualizar_producto(
                "nonexistent-id",
                nombre="New Name"
            )
    
    def test_actualizar_stock_increase(self, inventario_manager, sample_productos, db_session):
        """Test increasing product stock"""
        producto_id = sample_productos[0].id
        initial_stock = sample_productos[0].stock
        
        inventario_manager.actualizar_stock(producto_id, 50)
        
        # Verify stock increased
        db_session.refresh(sample_productos[0])
        assert sample_productos[0].stock == initial_stock + 50
    
    def test_actualizar_stock_decrease(self, inventario_manager, sample_productos, db_session):
        """Test decreasing product stock"""
        producto_id = sample_productos[0].id
        initial_stock = sample_productos[0].stock
        
        inventario_manager.actualizar_stock(producto_id, -10)
        
        # Verify stock decreased
        db_session.refresh(sample_productos[0])
        assert sample_productos[0].stock == initial_stock - 10
    
    def test_actualizar_stock_insufficient(self, inventario_manager, sample_productos):
        """Test decreasing stock below zero"""
        producto_id = sample_productos[0].id
        current_stock = sample_productos[0].stock
        
        with pytest.raises(StockInsuficienteError):
            inventario_manager.actualizar_stock(producto_id, -(current_stock + 100))
    
    def test_eliminar_producto_soft_delete(self, inventario_manager, sample_productos, db_session):
        """Test soft delete (deactivate) product"""
        producto_id = sample_productos[0].id
        
        inventario_manager.eliminar_producto(producto_id, forzar=False)
        
        # Verify product is deactivated
        producto = db_session.query(Producto).filter(Producto.id == producto_id).first()
        assert producto is not None
        assert producto.activo is False
    
    def test_eliminar_producto_hard_delete(self, inventario_manager, sample_productos, db_session):
        """Test hard delete product"""
        producto_id = sample_productos[4].id  # Use last product
        
        inventario_manager.eliminar_producto(producto_id, forzar=True)
        
        # Verify product is deleted
        producto = db_session.query(Producto).filter(Producto.id == producto_id).first()
        assert producto is None
    
    def test_obtener_categorias(self, inventario_manager, sample_productos):
        """Test getting unique categories"""
        categorias = inventario_manager.obtener_categorias()
        
        assert len(categorias) > 0
        assert "Bebidas" in categorias
        assert "Panadería" in categorias
        assert "Lácteos" in categorias
    
    def test_obtener_productos_bajo_stock(self, inventario_manager, sample_productos, db_session):
        """Test getting low stock products"""
        # Set one product to low stock
        sample_productos[4].stock = 5
        db_session.commit()
        
        productos_bajo_stock = inventario_manager.obtener_productos_bajo_stock(umbral=10)
        
        assert len(productos_bajo_stock) > 0
        assert any(p['stock'] <= 10 for p in productos_bajo_stock)
    
    def test_obtener_valor_total_inventario(self, inventario_manager, sample_productos):
        """Test calculating total inventory value"""
        valor_total = inventario_manager.obtener_valor_total_inventario()
        
        assert valor_total > 0
        
        # Calculate expected value
        expected = sum(float(p.precio) * p.stock for p in sample_productos)
        assert abs(valor_total - expected) < 0.01  # Allow small floating point difference
    
    def test_generar_reporte_inventario(self, inventario_manager, sample_productos):
        """Test generating inventory report"""
        reporte = inventario_manager.generar_reporte_inventario()
        
        assert 'total_productos' in reporte
        assert 'valor_total' in reporte
        assert 'productos_bajo_stock' in reporte
        assert 'categorias' in reporte
        
        assert reporte['total_productos'] == len(sample_productos)
        assert reporte['valor_total'] > 0
