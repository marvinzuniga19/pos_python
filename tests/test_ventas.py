"""
Tests para el servicio de ventas con SQLAlchemy
"""
import pytest
import os
from datetime import date, datetime

# Configurar entorno de testing
os.environ['ENVIRONMENT'] = 'testing'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = 'test-secret-key-for-testing'

from pos_system.services.ventas_sql import VentasManager
from pos_system.services.inventario_sql import InventarioManager
from pos_system.exceptions import (
    VentaNoEncontradaError, 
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
def ventas_manager():
    """Fixture para crear instancia del gestor de ventas"""
    return VentasManager()


@pytest.fixture
def inventario_manager():
    """Fixture para crear instancia del gestor de inventario"""
    return InventarioManager()


@pytest.fixture
def productos_prueba(inventario_manager):
    """Fixture para crear productos de prueba"""
    productos = {}
    
    # Crear productos con stock suficiente
    productos['laptop'] = inventario_manager.agregar_producto(
        "Laptop Test", 1500.0, 10, "VTEST001", "Laptop para testing"
    )
    productos['mouse'] = inventario_manager.agregar_producto(
        "Mouse Test", 50.0, 20, "VTEST002", "Mouse para testing"
    )
    productos['teclado'] = inventario_manager.agregar_producto(
        "Teclado Test", 80.0, 15, "VTEST003", "Teclado para testing"
    )
    
    return productos


class TestVentasManager:
    """Tests para VentasManager"""
    
    def test_crear_venta_exitosa(self, ventas_manager, productos_prueba):
        """Test crear venta exitosamente"""
        carrito = [
            {
                'producto_id': productos_prueba['laptop'].id,
                'cantidad': 1,
                'descuento': 0
            },
            {
                'producto_id': productos_prueba['mouse'].id,
                'cantidad': 2,
                'descuento': 10
            }
        ]
        
        venta = ventas_manager.crear_venta(
            carrito=carrito,
            cliente="Cliente Test",
            forma_pago="efectivo"
        )
        
        assert venta is not None
        assert venta.id is not None
        assert venta.cliente == "Cliente Test"
        assert venta.forma_pago == "efectivo"
        assert venta.estado == "completada"
        assert len(venta.detalles) == 2
        
        # Verificar cálculos
        subtotal_esperado = 1500.0 + (50.0 * 2 * 0.9)  # 1500 + 90 = 1590
        assert abs(venta.subtotal - subtotal_esperado) < 0.01
        
        # Verificar stock actualizado
        inventario = InventarioManager()
        laptop_actualizada = inventario.obtener_producto(productos_prueba['laptop'].id)
        mouse_actualizado = inventario.obtener_producto(productos_prueba['mouse'].id)
        
        assert laptop_actualizada.stock == 9  # 10 - 1
        assert mouse_actualizado.stock == 18  # 20 - 2
    
    def test_crear_venta_carrito_vacio_falla(self, ventas_manager):
        """Test que falla al crear venta con carrito vacío"""
        with pytest.raises(ValidationError, match="carrito.*vacío"):
            ventas_manager.crear_venta(carrito=[])
    
    def test_crear_venta_stock_insuficiente(self, ventas_manager, productos_prueba):
        """Test que falla al crear venta con stock insuficiente"""
        carrito = [
            {
                'producto_id': productos_prueba['laptop'].id,
                'cantidad': 15,  # Más de lo disponible (10)
                'descuento': 0
            }
        ]
        
        with pytest.raises(StockInsuficienteError, match="Stock insuficiente"):
            ventas_manager.crear_venta(carrito=carrito)
    
    def test_crear_venta_producto_inexistente(self, ventas_manager):
        """Test que falla al crear venta con producto inexistente"""
        carrito = [
            {
                'producto_id': 'ID-INEXISTENTE',
                'cantidad': 1,
                'descuento': 0
            }
        ]
        
        with pytest.raises(ValidationError, match="Producto no encontrado"):
            ventas_manager.crear_venta(carrito=carrito)
    
    def test_crear_venta_descuento_invalido(self, ventas_manager, productos_prueba):
        """Test que falla al crear venta con descuento inválido"""
        carrito = [
            {
                'producto_id': productos_prueba['mouse'].id,
                'cantidad': 1,
                'descuento': 150  # Mayor a 100
            }
        ]
        
        with pytest.raises(ValidationError, match="Descuento inválido"):
            ventas_manager.crear_venta(carrito=carrito)
    
    def test_obtener_venta_existente(self, ventas_manager, productos_prueba):
        """Test obtener venta existente"""
        # Crear venta
        carrito = [{'producto_id': productos_prueba['teclado'].id, 'cantidad': 1, 'descuento': 0}]
        venta_creada = ventas_manager.crear_venta(carrito=carrito)
        
        # Obtener venta
        venta_obtenida = ventas_manager.obtener_venta(venta_creada.id)
        
        assert venta_obtenida is not None
        assert venta_obtenida.id == venta_creada.id
        assert len(venta_obtenida.detalles) == 1
        assert venta_obtenida.detalles[0].producto.nombre == "Teclado Test"
    
    def test_obtener_venta_inexistente(self, ventas_manager):
        """Test obtener venta inexistente"""
        resultado = ventas_manager.obtener_venta("ID-INEXISTENTE")
        assert resultado is None
    
    def test_buscar_ventas_con_termino(self, ventas_manager, productos_prueba):
        """Test buscar ventas por término"""
        # Crear ventas
        ventas_manager.crear_venta(
            [{'producto_id': productos_prueba['laptop'].id, 'cantidad': 1, 'descuento': 0}],
            cliente="Juan Pérez"
        )
        ventas_manager.crear_venta(
            [{'producto_id': productos_prueba['mouse'].id, 'cantidad': 1, 'descuento': 0}],
            cliente="María García"
        )
        
        ventas, total = ventas_manager.buscar_ventas(termino="Juan")
        
        assert len(ventas) == 1
        assert total == 1
        assert "Juan" in ventas[0].cliente
    
    def test_buscar_ventas_por_fecha(self, ventas_manager, productos_prueba):
        """Test buscar ventas por rango de fechas"""
        # Crear venta
        ventas_manager.crear_venta(
            [{'producto_id': productos_prueba['teclado'].id, 'cantidad': 1, 'descuento': 0}],
            cliente="Test Fecha"
        )
        
        # Buscar por fecha de hoy
        ventas, total = ventas_manager.buscar_ventas(
            fecha_inicio=date.today(),
            fecha_fin=date.today()
        )
        
        assert len(ventas) >= 1
        assert total >= 1
        assert all(v.fecha.date() == date.today() for v in ventas)
    
    def test_buscar_ventas_con_paginacion(self, ventas_manager, productos_prueba):
        """Test paginación en búsqueda de ventas"""
        # Crear múltiples ventas
        for i in range(5):
            ventas_manager.crear_venta(
                [{'producto_id': productos_prueba['mouse'].id, 'cantidad': 1, 'descuento': 0}],
                cliente=f"Cliente {i+1}"
            )
        
        # Primera página (2 ventas)
        ventas, total = ventas_manager.buscar_ventas(page=1, per_page=2)
        assert len(ventas) == 2
        assert total >= 5
        
        # Segunda página
        ventas2, _ = ventas_manager.buscar_ventas(page=2, per_page=2)
        assert len(ventas2) == 2
        assert ventas[0].id != ventas2[0].id  # Verificar que son diferentes
    
    def test_cancelar_venta_exitosa(self, ventas_manager, productos_prueba):
        """Test cancelar venta exitosamente"""
        # Crear venta
        carrito = [{'producto_id': productos_prueba['laptop'].id, 'cantidad': 2, 'descuento': 0}]
        venta = ventas_manager.crear_venta(carrito=carrito)
        
        # Verificar stock reducido
        inventario = InventarioManager()
        laptop = inventario.obtener_producto(productos_prueba['laptop'].id)
        stock_antes_cancelar = laptop.stock
        
        # Cancelar venta
        resultado = ventas_manager.cancelar_venta(venta.id, "Error del cliente")
        
        assert resultado is True
        
        # Verificar venta cancelada
        venta_cancelada = ventas_manager.obtener_venta(venta.id)
        assert venta_cancelada.estado == "cancelada"
        
        # Verificar stock devuelto
        laptop_despues = inventario.obtener_producto(productos_prueba['laptop'].id)
        assert laptop_despues.stock == stock_antes_cancelar + 2
    
    def test_cancelar_venta_inexistente(self, ventas_manager):
        """Test cancelar venta inexistente"""
        with pytest.raises(VentaNoEncontradaError):
            ventas_manager.cancelar_venta("ID-INEXISTENTE")
    
    def test_cancelar_venta_ya_cancelada(self, ventas_manager, productos_prueba):
        """Test cancelar venta ya cancelada"""
        # Crear y cancelar venta
        carrito = [{'producto_id': productos_prueba['mouse'].id, 'cantidad': 1, 'descuento': 0}]
        venta = ventas_manager.crear_venta(carrito=carrito)
        ventas_manager.cancelar_venta(venta.id)
        
        # Intentar cancelar nuevamente
        with pytest.raises(ValidationError, match="No se puede cancelar"):
            ventas_manager.cancelar_venta(venta.id)
    
    def test_obtener_productos_mas_vendidos(self, ventas_manager, productos_prueba):
        """Test obtener productos más vendidos"""
        # Crear ventas
        ventas_manager.crear_venta([
            {'producto_id': productos_prueba['laptop'].id, 'cantidad': 3, 'descuento': 0}
        ])
        ventas_manager.crear_venta([
            {'producto_id': productos_prueba['mouse'].id, 'cantidad': 5, 'descuento': 0}
        ])
        ventas_manager.crear_venta([
            {'producto_id': productos_prueba['teclado'].id, 'cantidad': 2, 'descuento': 0}
        ])
        
        productos_vendidos = ventas_manager.obtener_productos_mas_vendidos(limite=3)
        
        assert len(productos_vendidos) == 3
        # El mouse debería estar primero (5 unidades)
        assert productos_vendidos[0]['nombre'] == "Mouse Test"
        assert productos_vendidos[0]['cantidad_vendida'] == 5
    
    def test_obtener_metricas_diarias(self, ventas_manager, productos_prueba):
        """Test obtener métricas diarias"""
        # Crear venta de hoy
        ventas_manager.crear_venta([
            {'producto_id': productos_prueba['laptop'].id, 'cantidad': 1, 'descuento': 0}
        ])
        
        metricas = ventas_manager.obtener_metricas_diarias(dias=1)
        
        assert len(metricas) == 1
        assert metricas[0]['cantidad_ventas'] == 1
        assert metricas[0]['total_ventas'] > 0
        assert metricas[0]['productos_vendidos'] == 1
    
    def test_generar_reporte_ventas(self, ventas_manager, productos_prueba):
        """Test generar reporte completo de ventas"""
        # Crear varias ventas
        ventas_manager.crear_venta([
            {'producto_id': productos_prueba['laptop'].id, 'cantidad': 1, 'descuento': 0}
        ], cliente="Cliente A", forma_pago="efectivo")
        
        ventas_manager.crear_venta([
            {'producto_id': productos_prueba['mouse'].id, 'cantidad': 2, 'descuento': 10}
        ], cliente="Cliente B", forma_pago="tarjeta")
        
        reporte = ventas_manager.generar_reporte_ventas()
        
        # Verificar estructura del reporte
        assert 'resumen' in reporte
        assert 'productos_mas_vendidos' in reporte
        assert 'ventas_por_forma_pago' in reporte
        assert 'metricas_diarias' in reporte
        assert 'timestamp' in reporte
        
        # Verificar datos del resumen
        assert reporte['resumen']['total_ventas'] == 2
        assert reporte['resumen']['total_ingresos'] > 0
        
        # Verificar ventas por forma de pago
        assert 'efectivo' in reporte['ventas_por_forma_pago']
        assert 'tarjeta' in reporte['ventas_por_forma_pago']
    
    def test_obtener_ventas_del_dia(self, ventas_manager, productos_prueba):
        """Test obtener ventas del día"""
        # Crear venta de hoy
        ventas_manager.crear_venta([
            {'producto_id': productos_prueba['teclado'].id, 'cantidad': 1, 'descuento': 0}
        ])
        
        ventas_hoy = ventas_manager.obtener_ventas_del_dia()
        
        assert len(ventas_hoy) >= 1
        assert all(v.fecha.date() == date.today() for v in ventas_hoy)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])