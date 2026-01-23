"""
Tests para el servicio de lector de código de barras
"""
import pytest
import os
import time
from unittest.mock import Mock, patch

# Configurar entorno de testing
os.environ['ENVIRONMENT'] = 'testing'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = 'test-secret-key-for-testing'
os.environ['LOG_LEVEL'] = 'WARNING'  # Reducir verbosity en tests

from pos_system.services.barcode_reader import BarcodeReaderService, BarcodeScanResult
from pos_system.services.inventario_sql import InventarioManager
from pos_system.services.inventario_barcode import InventoryBarcodeService
from pos_system.exceptions import ProductoNoEncontradoError, ValidationError
from config.database import create_tables, SessionLocal


class TestBarcodeReaderService:
    """Tests para BarcodeReaderService"""
    
    @pytest.fixture
    def barcode_service(self):
        """Fixture para crear instancia del servicio"""
        return BarcodeReaderService()
    
    def test_validate_barcode_data_valid(self, barcode_service):
        """Test validación de código de barras válido"""
        # EAN13 válido
        is_valid, error = barcode_service.validate_barcode_data("1234567890123", "EAN13")
        assert is_valid is True
        assert error == ""
        
        # Code 128 válido
        is_valid, error = barcode_service.validate_barcode_data("ABC123", "CODE128")
        assert is_valid is True
        assert error == ""
        
        # Código genérico válido
        is_valid, error = barcode_service.validate_barcode_data("TEST123")
        assert is_valid is True
        assert error == ""
    
    def test_validate_barcode_data_invalid(self, barcode_service):
        """Test validación de código de barras inválido"""
        # Vacío
        is_valid, error = barcode_service.validate_barcode_data("", "EAN13")
        assert is_valid is False
        assert "vacío" in error.lower()
        
        # EAN13 con longitud incorrecta
        is_valid, error = barcode_service.validate_barcode_data("123", "EAN13")
        assert is_valid is False
        assert "longitud" in error.lower()
        
        # EAN13 con caracteres no numéricos
        is_valid, error = barcode_service.validate_barcode_data("ABCDEFGHIJKLM", "EAN13")
        assert is_valid is False
        assert "formato" in error.lower()
    
    def test_detect_barcode_type(self, barcode_service):
        """Test detección de tipo de código de barras"""
        # EAN13
        barcode_type = barcode_service.validate_barcode_data.detect_barcode_type("1234567890123")
        assert barcode_type == "EAN13"
        
        # EAN8
        barcode_type = barcode_service.validate_barcode_data.detect_barcode_type("12345678")
        assert barcode_type == "EAN8"
        
        # UPC-A
        barcode_type = barcode_service.validate_barcode_data.detect_barcode_type("123456789012")
        assert barcode_type == "UPCA"
        
        # Code 39
        barcode_type = barcode_service.validate_barcode_data.detect_barcode_type("ABC-123")
        assert barcode_type == "CODE39"
        
        # Desconocido pero válido
        barcode_type = barcode_service.validate_barcode_data.detect_barcode_type("TEST123XYZ")
        assert barcode_type == "UNKNOWN"
    
    def test_calculate_quality(self, barcode_service):
        """Test cálculo de calidad de detección"""
        # Crear mock de barcode con diferentes calidades
        class MockBarcode:
            def __init__(self, quality=0.5, rect=(10, 10, 100, 50)):
                self.quality = quality
                self.rect = rect
                self.type = "EAN13"
        
        # Calidad alta
        barcode_high = MockBarcode(quality=0.9, rect=(10, 10, 300, 150))
        quality = barcode_service._calculate_quality(barcode_high)
        assert quality > 0.8
        
        # Calidad baja
        barcode_low = MockBarcode(quality=0.3, rect=(10, 10, 30, 15))
        quality = barcode_service._calculate_quality(barcode_low)
        assert quality < 0.5
        
        # Sin quality attribute
        barcode_no_quality = MockBarcode(rect=(10, 10, 100, 50))
        barcode_no_quality.quality = None
        quality = barcode_service._calculate_quality(barcode_no_quality)
        assert 0 <= quality <= 1.0
    
    def test_scan_cooldown(self, barcode_service):
        """Test cooldown entre escaneos del mismo código"""
        barcode_service._scan_cooldown = 0.1
        
        # Primer escaneo
        result1 = BarcodeScanResult(
            barcode_type="EAN13",
            data="1234567890123",
            quality=0.8,
            timestamp=time.time(),
            bbox=(10, 10, 100, 50)
        )
        
        # No debe ser duplicado inicialmente
        assert not barcode_service._is_duplicate(result1)
        barcode_service._mark_as_scanned(result1)
        
        # Debe ser duplicado in cooldown
        assert barcode_service._is_duplicate(result1)
        
        # Esperar cooldown
        time.sleep(0.15)
        
        # Ya no debe ser duplicado
        assert not barcode_service._is_duplicate(result1)
    
    def test_get_stats(self, barcode_service):
        """Test obtención de estadísticas"""
        # Inicializar estadísticas
        barcode_service._update_stats("EAN13", True)
        barcode_service._update_stats("CODE128", True)
        barcode_service._update_stats(None, False)
        
        stats = barcode_service.get_stats()
        
        assert stats['total_scans'] == 3
        assert stats['successful_scans'] == 2
        assert stats['failed_scans'] == 1
        assert 'EAN13' in stats['formats_detected']
        assert 'CODE128' in stats['formats_detected']
        assert stats['formats_detected']['EAN13'] == 1
        assert stats['formats_detected']['CODE128'] == 1
        assert stats['success_rate'] == pytest.approx(0.667, rel=0.01)
        assert stats['failure_rate'] == pytest.approx(0.333, rel=0.01)
    
    def test_camera_config(self, barcode_service):
        """Test configuración de cámara"""
        barcode_service.set_camera_config(
            camera_index=1,
            resolution=(800, 600),
            fps=25
        )
        
        assert barcode_service._camera_index == 1
        assert barcode_service._resolution == (800, 600)
        assert barcode_service._fps == 25
    
    def test_set_scan_cooldown(self, barcode_service):
        """Test configuración de cooldown"""
        barcode_service.set_scan_cooldown(2.5)
        assert barcode_service._scan_cooldown == 2.5
        
        # Cooldown negativo debe lanzar error
        with pytest.raises(ValidationError):
            barcode_service.set_scan_cooldown(-1.0)


class TestInventoryBarcodeService:
    """Tests para InventoryBarcodeService"""
    
    @pytest.fixture
    def inventory_barcode_service(self):
        """Fixture para crear servicio de inventario con códigos"""
        return InventoryBarcodeService()
    
    @pytest.fixture
    def sample_product(self, inventory_barcode_service):
        """Fixture para crear producto de prueba"""
        # Agregar producto con código de barras
        producto = inventory_barcode_service.inventario_service.agregar_producto(
            nombre="Producto Test",
            precio=100.0,
            stock=50,
            codigo_barras="TEST001"
        )
        return producto
    
    def test_scan_product_existing(self, inventory_barcode_service, sample_product):
        """Test escanear producto existente"""
        result = inventory_barcode_service.scan_product_by_barcode("TEST001")
        
        assert result is not None
        assert result['nombre'] == "Producto Test"
        assert result['precio'] == 100.0
        assert result['stock'] == 50
        assert result['codigo_barras'] == "TEST001"
    
    def test_scan_product_nonexistent(self, inventory_barcode_service):
        """Test escanear producto no existente"""
        result = inventory_barcode_service.scan_product_by_barcode("NONEXISTENT")
        assert result is None
    
    def test_scan_product_invalid_barcode(self, inventory_barcode_service):
        """Test escanear con código inválido"""
        result = inventory_barcode_service.scan_product_by_barcode("")
        assert result is None
        
        result = inventory_barcode_service.scan_product_by_barcode("   ")
        assert result is None
    
    def test_add_product_from_barcode(self, inventory_barcode_service):
        """Test agregar producto desde código de barras"""
        result = inventory_barcode_service.add_product_from_barcode(
            barcode_data="TEST002",
            nombre="Producto desde Código",
            precio=25.50,
            stock=100,
            descripcion="Descripción de prueba",
            categoria="Categoría Test"
        )
        
        assert result is not None
        assert result['nombre'] == "Producto desde Código"
        assert result['precio'] == 25.50
        assert result['stock'] == 100
        assert result['codigo_barras'] == "TEST002"
        assert result['descripcion'] == "Descripción de prueba"
        assert result['categoria'] == "Categoría Test"
    
    def test_add_product_duplicate_barcode(self, inventory_barcode_service, sample_product):
        """Test agregar producto con código duplicado"""
        # Intentar agregar producto con mismo código
        result = inventory_barcode_service.add_product_from_barcode(
            barcode_data="TEST001",
            nombre="Otro Producto"
        )
        
        assert result is None  # Debe fallar por duplicado
    
    def test_update_stock_from_barcode(self, inventory_barcode_service, sample_product):
        """Test actualizar stock desde código de barras"""
        # Aumentar stock
        result = inventory_barcode_service.update_product_stock_from_barcode("TEST001", 10)
        assert result is True
        
        # Verificar stock actualizado
        producto_actualizado = inventory_barcode_service.inventario_service.obtener_producto_por_codigo_barras("TEST001")
        assert producto_actualizado.stock == 60  # 50 + 10
        
        # Reducir stock
        result = inventory_barcode_service.update_product_stock_from_barcode("TEST001", -20)
        assert result is True
        
        # Verificar stock actualizado
        producto_actualizado = inventory_barcode_service.inventario_service.obtener_producto_por_codigo_barras("TEST001")
        assert producto_actualizado.stock == 40  # 60 - 20
    
    def test_update_stock_insufficient(self, inventory_barcode_service, sample_product):
        """Test actualizar stock insuficiente"""
        # Intentar reducir más stock del disponible
        result = inventory_barcode_service.update_product_from_barcode("TEST001", -100)
        assert result is False  # Debe fallar por stock insuficiente
    
    def test_update_stock_nonexistent(self, inventory_barcode_service):
        """Test actualizar stock de producto inexistente"""
        result = inventory_barcode_service.update_product_stock_from_barcode("NONEXISTENT", 10)
        assert result is False
    
    def test_get_barcode_statistics(self, inventory_barcode_service, sample_product):
        """Test obtener estadísticas de códigos de barras"""
        # Realizar algunas operaciones para generar estadísticas
        inventory_barcode_service.scan_product_by_barcode("TEST001")  # Exitoso
        inventory_barcode_service.scan_product_by_barcode("NONEXIST")   # Fallido
        
        stats = inventory_barcode_service.get_barcode_statistics()
        
        assert stats['successful_lookups'] == 1
        assert stats['failed_lookups'] == 1
        assert stats['success_rate'] == 0.5
        assert stats['failure_rate'] == 0.5
        assert stats['total_products'] >= 1
        assert stats['products_with_barcodes'] >= 1
        assert stats['barcode_coverage'] >= 0.0
    
    def test_reset_statistics(self, inventory_barcode_service):
        """Test reiniciar estadísticas"""
        # Generar algunas estadísticas
        inventory_barcode_service.scan_product_by_barcode("TEST001")
        inventory_barcode_service.reset_statistics()
        
        stats = inventory_barcode_service.get_barcode_statistics()
        assert stats['successful_lookups'] == 0
        assert stats['failed_lookups'] == 0
        assert stats['products_added'] == 0
        assert stats['products_updated'] == 0
    
    def test_batch_import_from_barcodes(self, inventory_barcode_service):
        """Test importación masiva desde códigos de barras"""
        barcode_list = [
            {'barcode': 'BATCH001', 'nombre': 'Batch 1', 'precio': 10.0, 'stock': 50},
            {'barcode': 'BATCH002', 'nombre': 'Batch 2', 'precio': 20.0, 'stock': 30, 'categoria': 'Test'},
            {'barcode': 'INVALID', 'nombre': '', 'precio': -5, 'stock': 0}  # Invalido
        ]
        
        result = inventory_barcode_service.batch_import_from_barcodes(barcode_list)
        
        assert result['total'] == 3
        assert result['importados'] == 2  # Solo los válidos
        assert result['fallidos'] == 1
        
        # Verificar productos importados
        producto1 = inventory_barcode_service.inventario_service.obtener_producto_por_codigo_barras("BATCH001")
        assert producto1 is not None
        assert producto1.nombre == "Batch 1"
        
        producto2 = inventory_barcode_service.inventario_service.obtener_producto_por_codigo_barras("BATCH002")
        assert producto2 is not None
        assert producto2.categoria == "Test"
    
    def test_scan_callbacks(self, inventory_barcode_service):
        """Test callbacks de escaneo"""
        events = []
        
        def callback(event_type, data):
            events.append((event_type, data))
        
        inventory_barcode_service.add_scan_callback(callback)
        
        # Realizar escaneo
        inventory_barcode_service.scan_product_by_barcode("TEST001")
        inventory_barcode_service.scan_product_by_barcode("NONEXIST")
        
        # Verificar eventos capturados
        assert len(events) == 2
        assert events[0][0] == 'product_found'
        assert events[1][0] == 'product_not_found'
        assert 'barcode' in events[0][1]
        assert events[0][1]['barcode'] == 'TEST001'
        
        # Remover callback
        inventory_barcode_service.remove_scan_callback(callback)
        
        # Realizar otro escaneo - no debe generar eventos
        inventory_barcode_service.scan_product_by_barcode("TEST001")
        assert len(events) == 2  # Sin cambios


if __name__ == '__main__':
    pytest.main([__file__, '-v'])