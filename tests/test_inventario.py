"""
Tests para el servicio de inventario con SQLAlchemy
"""
import pytest
import tempfile
import os
from datetime import datetime

# Configurar entorno de testing
os.environ['ENVIRONMENT'] = 'testing'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = 'test-secret-key-for-testing'

from pos_system.services.inventario_sql import InventarioManager
from pos_system.exceptions import (
    ProductoNoEncontradoError, 
    StockInsuficienteError, 
    ValidationError
)
from config.database import create_tables, SessionLocal


@pytest.fixture
def db_session():
    """Fixture para crear base de datos de prueba en memoria"""
    engine = create_tables()
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def inventario_manager():
    """Fixture para crear instancia del gestor de inventario"""
    return InventarioManager()


class TestInventarioManager:
    """Tests para InventarioManager"""
    
    def test_agregar_producto_exitoso(self, inventario_manager):
        """Test agregar producto exitosamente"""
        producto = inventario_manager.agregar_producto(
            nombre="Laptop Test",
            precio=1500.0,
            stock=10,
            codigo_barras="TEST001",
            descripcion="Laptop para testing",
            categoria="Electrónica"
        )
        
        assert producto is not None
        assert producto.nombre == "Laptop Test"
        assert producto.precio == 1500.0
        assert producto.stock == 10
        assert producto.codigo_barras == "TEST001"
        assert producto.activo is True
    
    def test_agregar_producto_nombre_vacio_falla(self, inventario_manager):
        """Test que falla al agregar producto con nombre vacío"""
        with pytest.raises(ValidationError, match="nombre.*requerido"):
            inventario_manager.agregar_producto("", 100.0, 5)
    
    def test_agregar_producto_precio_negativo_falla(self, inventario_manager):
        """Test que falla al agregar producto con precio negativo"""
        with pytest.raises(ValidationError, match="precio.*mayor a 0"):
            inventario_manager.agregar_producto("Test", -50.0, 5)
    
    def test_agregar_producto_stock_negativo_falla(self, inventario_manager):
        """Test que falla al agregar producto con stock negativo"""
        with pytest.raises(ValidationError, match="stock.*negativo"):
            inventario_manager.agregar_producto("Test", 100.0, -5)
    
    def test_obtener_producto_existente(self, inventario_manager):
        """Test obtener producto existente"""
        # Crear producto
        producto_creado = inventario_manager.agregar_producto(
            "Mouse Test", 50.0, 15, "TEST002"
        )
        
        # Obtener producto
        producto_obtenido = inventario_manager.obtener_producto(producto_creado.id)
        
        assert producto_obtenido is not None
        assert producto_obtenido.id == producto_creado.id
        assert producto_obtenido.nombre == "Mouse Test"
    
    def test_obtener_producto_inexistente(self, inventario_manager):
        """Test obtener producto inexistente"""
        resultado = inventario_manager.obtener_producto("ID-INEXISTENTE")
        assert resultado is None
    
    def test_obtener_producto_por_codigo_barras(self, inventario_manager):
        """Test buscar producto por código de barras"""
        inventario_manager.agregar_producto(
            "Teclado Test", 80.0, 12, "TEST003"
        )
        
        producto = inventario_manager.obtener_producto_por_codigo_barras("TEST003")
        
        assert producto is not None
        assert producto.nombre == "Teclado Test"
        assert producto.codigo_barras == "TEST003"
    
    def test_buscar_productos_con_termino(self, inventario_manager):
        """Test buscar productos por término"""
        # Crear productos
        inventario_manager.agregar_producto("Laptop Gamer", 2000.0, 5, "TEST004")
        inventario_manager.agregar_producto("Laptop Office", 1200.0, 8, "TEST005")
        inventario_manager.agregar_producto("Mouse Gamer", 60.0, 20, "TEST006")
        
        productos, total = inventario_manager.buscar_productos(termino="Laptop")
        
        assert len(productos) == 2
        assert total == 2
        assert all("Laptop" in p.nombre for p in productos)
    
    def test_buscar_productos_por_categoria(self, inventario_manager):
        """Test buscar productos por categoría"""
        # Crear productos
        inventario_manager.agregar_producto("Monitor 24", 300.0, 10, "TEST007", categoria="Monitores")
        inventario_manager.agregar_producto("Monitor 27", 500.0, 5, "TEST008", categoria="Monitores")
        inventario_manager.agregar_producto("Teclado", 80.0, 15, "TEST009", categoria="Accesorios")
        
        productos, total = inventario_manager.buscar_productos(categoria="Monitores")
        
        assert len(productos) == 2
        assert total == 2
        assert all(p.categoria == "Monitores" for p in productos)
    
    def test_buscar_productos_con_paginacion(self, inventario_manager):
        """Test paginación en búsqueda de productos"""
        # Crear varios productos
        for i in range(15):
            inventario_manager.agregar_producto(
                f"Producto {i+1}", 100.0 + i, 10, f"TEST{10+i}"
            )
        
        # Primera página (5 productos)
        productos, total = inventario_manager.buscar_productos(page=1, per_page=5)
        assert len(productos) == 5
        assert total >= 15
        
        # Segunda página
        productos2, _ = inventario_manager.buscar_productos(page=2, per_page=5)
        assert len(productos2) == 5
        assert productos[0].id != productos2[0].id  # Verificar que son diferentes
    
    def test_actualizar_producto(self, inventario_manager):
        """Test actualizar información de producto"""
        producto = inventario_manager.agregar_producto(
            "Producto Original", 100.0, 10, "TEST010"
        )
        
        resultado = inventario_manager.actualizar_producto(
            producto.id, 
            nombre="Producto Actualizado",
            precio=150.0,
            stock=20
        )
        
        assert resultado is True
        
        # Verificar cambios
        producto_actualizado = inventario_manager.obtener_producto(producto.id)
        assert producto_actualizado.nombre == "Producto Actualizado"
        assert producto_actualizado.precio == 150.0
        assert producto_actualizado.stock == 20
    
    def test_actualizar_producto_inexistente(self, inventario_manager):
        """Test actualizar producto inexistente"""
        with pytest.raises(ProductoNoEncontradoError):
            inventario_manager.actualizar_producto("ID-INEXISTENTE", nombre="Test")
    
    def test_actualizar_stock_positivo(self, inventario_manager):
        """Test actualizar stock con cantidad positiva"""
        producto = inventario_manager.agregar_producto("Stock Test", 100.0, 10, "TEST011")
        
        resultado = inventario_manager.actualizar_stock(producto.id, 5)
        
        assert resultado is True
        
        producto_actualizado = inventario_manager.obtener_producto(producto.id)
        assert producto_actualizado.stock == 15
    
    def test_actualizar_stock_negativo_con_stock_suficiente(self, inventario_manager):
        """Test actualizar stock con cantidad negativa y stock suficiente"""
        producto = inventario_manager.agregar_producto("Stock Neg Test", 100.0, 10, "TEST012")
        
        resultado = inventario_manager.actualizar_stock(producto.id, -3)
        
        assert resultado is True
        
        producto_actualizado = inventario_manager.obtener_producto(producto.id)
        assert producto_actualizado.stock == 7
    
    def test_actualizar_stock_negativo_sin_stock_suficiente(self, inventario_manager):
        """Test actualizar stock con cantidad negativa y stock insuficiente"""
        producto = inventario_manager.agregar_producto("Stock Insuf Test", 100.0, 2, "TEST013")
        
        with pytest.raises(StockInsuficienteError, match="Stock insuficiente"):
            inventario_manager.actualizar_stock(producto.id, -5)
    
    def test_actualizar_stock_producto_inexistente(self, inventario_manager):
        """Test actualizar stock de producto inexistente"""
        with pytest.raises(ProductoNoEncontradoError):
            inventario_manager.actualizar_stock("ID-INEXISTENTE", 5)
    
    def test_eliminar_producto_logico(self, inventario_manager):
        """Test eliminación lógica de producto"""
        producto = inventario_manager.agregar_producto("Para Eliminar", 50.0, 5, "TEST014")
        
        resultado = inventario_manager.eliminar_producto(producto.id)
        
        assert resultado is True
        
        # Producto debe existir pero estar inactivo
        producto_inactivo = inventario_manager.obtener_producto(producto.id)
        assert producto_inactivo is not None
        assert producto_inactivo.activo is False
        
        # No debe aparecer en búsquedas de productos activos
        productos, _ = inventario_manager.buscar_productos(solo_activos=True)
        assert not any(p.id == producto.id for p in productos)
    
    def test_obtener_categorias(self, inventario_manager):
        """Test obtener lista de categorías"""
        # Crear productos con diferentes categorías
        inventario_manager.agregar_producto("Cat 1", 100.0, 5, "TEST015", categoria="Electrónica")
        inventario_manager.agregar_producto("Cat 2", 200.0, 3, "TEST016", categoría="Electrónica")  # Error intencional
        inventario_manager.agregar_producto("Cat 3", 150.0, 7, "TEST017", categoria="Oficina")
        
        categorias = inventario_manager.obtener_categorias()
        
        assert "Electrónica" in categorias
        assert "Oficina" in categorias
        assert isinstance(categorias, list)
    
    def test_obtener_productos_bajo_stock(self, inventario_manager):
        """Test obtener productos con stock bajo"""
        # Crear productos con diferentes niveles de stock
        inventario_manager.agregar_producto("Bajo Stock 1", 100.0, 3, "TEST018")
        inventario_manager.agregar_producto("Bajo Stock 2", 200.0, 8, "TEST019")
        inventario_manager.agregar_producto("Stock Normal", 150.0, 15, "TEST020")
        
        productos_bajo_stock = inventario_manager.obtener_productos_bajo_stock(umbral=10)
        
        assert len(productos_bajo_stock) == 2
        assert all(p.stock <= 10 for p in productos_bajo_stock)
        assert not any(p.id.endswith("TEST020") for p in productos_bajo_stock)
    
    def test_obtener_valor_total_inventario(self, inventario_manager):
        """Test calcular valor total del inventario"""
        # Crear productos conocidos
        inventario_manager.agregar_producto("Valor 1", 100.0, 10, "TEST021")  # 1000
        inventario_manager.agregar_producto("Valor 2", 50.0, 8, "TEST022")    # 400
        inventario_manager.agregar_producto("Valor 3", 200.0, 2, "TEST023")   # 400
        
        valor_total = inventario_manager.obtener_valor_total_inventario()
        
        assert valor_total == 1800.0
    
    def test_generar_reporte_inventario(self, inventario_manager):
        """Test generar reporte completo de inventario"""
        # Crear productos de prueba
        inventario_manager.agregar_producto("Report 1", 100.0, 15, "TEST024", categoría="A")  # Error intencional
        inventario_manager.agregar_producto("Report 2", 50.0, 3, "TEST025", categoria="B")
        inventario_manager.agregar_producto("Report 3", 200.0, 8, "TEST026", categoria="B")
        
        reporte = inventario_manager.generar_reporte_inventario()
        
        # Verificar estructura del reporte
        assert 'resumen' in reporte
        assert 'categorias' in reporte
        assert 'productos_por_categoria' in reporte
        assert 'alertas_stock' in reporte
        assert 'timestamp' in reporte
        
        # Verificar datos del resumen
        assert reporte['resumen']['total_productos_activos'] >= 3
        assert reporte['resumen']['valor_total_inventario'] > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])