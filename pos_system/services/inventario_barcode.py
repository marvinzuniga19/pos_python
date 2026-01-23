"""
Servicio extendido de Inventario con soporte para códigos de barras
Integra BarcodeReaderService con el inventario existente
"""
from typing import List, Optional, Dict, Tuple, Callable
from datetime import datetime
import time

from .inventario_sql import InventarioManager
from .barcode_reader import BarcodeReaderService, BarcodeScanResult
from .barcode_utils import BarcodeUtils
from ..exceptions import (
    ProductoNoEncontradoError, 
    ValidationError,
    StockInsuficienteError
)
from ..logging_config import get_logger
from ..config import get_config


class InventoryBarcodeService:
    """Servicio de inventario extendido con funcionalidad de códigos de barras"""
    
    def __init__(self):
        self.logger = get_logger('inventory_barcode')
        self.inventario_service = InventarioManager()
        self.barcode_service = BarcodeReaderService()
        self.config = get_config()
        
        # Cache de productos para búsqueda rápida
        self._product_cache = {}
        self._cache_timestamp = 0
        self._cache_ttl = 300  # 5 minutos
        
        # Callbacks personalizados
        self._scan_callbacks = []
        
        # Estadísticas específicas de escaneo
        self._scan_stats = {
            'successful_lookups': 0,
            'failed_lookups': 0,
            'products_added': 0,
            'products_updated': 0,
            'scan_session_start': time.time()
        }
    
    def add_scan_callback(self, callback: Callable):
        """Agregar callback para eventos de escaneo"""
        self._scan_callbacks.append(callback)
    
    def remove_scan_callback(self, callback: Callable):
        """Remover callback"""
        if callback in self._scan_callbacks:
            self._scan_callbacks.remove(callback)
    
    def scan_product_by_barcode(self, barcode_data: str) -> Optional[Dict]:
        """
        Escanear producto por código de barras
        
        Args:
            barcode_data: Código de barras escaneado
            
        Returns:
            Dict con información del producto o None si no se encuentra
        """
        try:
            # Validar y formatear código de barras
            barcode_data = BarcodeUtils.sanitize_barcode_input(barcode_data)
            if not barcode_data:
                self.logger.warning("Código de barras vacío o inválido")
                return None
            
            # Detectar tipo de código
            barcode_type = BarcodeUtils.detect_barcode_type(barcode_data)
            
            # Validar formato
            is_valid, error_msg = BarcodeUtils.validate_barcode(barcode_data, barcode_type)
            if not is_valid:
                self.logger.warning(f"Código inválido: {barcode_data} - {error_msg}")
                return None
            
            # Buscar producto en cache o base de datos
            producto = self._buscar_producto_con_cache(barcode_data)
            
            if producto:
                self._scan_stats['successful_lookups'] += 1
                
                # Ejecutar callbacks
                self._execute_scan_callbacks('product_found', {
                    'barcode': barcode_data,
                    'type': barcode_type,
                    'producto': producto,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
                return self._producto_to_dict(producto)
            else:
                self._scan_stats['failed_lookups'] += 1
                
                # Ejecutar callbacks
                self._execute_scan_callbacks('product_not_found', {
                    'barcode': barcode_data,
                    'type': barcode_type,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
                self.logger.info(f"Producto no encontrado para código: {barcode_data}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error escaneando producto: {e}")
            return None
    
    def add_product_from_barcode(self, barcode_data: str, nombre: str = "", 
                                   precio: float = 0.0, stock: int = 0,
                                   descripcion: str = "", categoria: str = "") -> Optional[Dict]:
        """
        Agregar producto desde código de barras
        
        Args:
            barcode_data: Código de barras
            nombre: Nombre del producto
            precio: Precio del producto
            stock: Stock inicial
            descripcion: Descripción
            categoria: Categoría
            
        Returns:
            Dict con información del producto agregado o None si falla
        """
        try:
            # Validar código de barras
            barcode_data = BarcodeUtils.sanitize_barcode_input(barcode_data)
            if not barcode_data:
                raise ValidationError("Código de barras requerido")
            
            barcode_type = BarcodeUtils.detect_barcode_type(barcode_data)
            is_valid, error_msg = BarcodeUtils.validate_barcode(barcode_data, barcode_type)
            if not is_valid:
                raise ValidationError(f"Código inválido: {error_msg}")
            
            # Verificar si el producto ya existe
            producto_existente = self.inventario_service.obtener_producto_por_codigo_barras(barcode_data)
            if producto_existente:
                raise ValidationError(f"Ya existe un producto con este código: {producto_existente.nombre}")
            
            # Usar nombre del código si no se proporciona
            if not nombre:
                nombre = f"Producto {barcode_data}"
            
            # Validar otros campos
            if precio <= 0:
                raise ValidationError("El precio debe ser mayor a 0")
            
            if stock < 0:
                raise ValidationError("El stock no puede ser negativo")
            
            # Agregar producto
            producto = self.inventario_service.agregar_producto(
                nombre=nombre.strip(),
                precio=precio,
                stock=stock,
                codigo_barras=barcode_data,
                descripcion=descripcion.strip() if descripcion else "",
                categoria=categoria.strip() if categoria else ""
            )
            
            # Limpiar cache
            self._clear_cache()
            
            self._scan_stats['products_added'] += 1
            
            # Ejecutar callbacks
            self._execute_scan_callbacks('product_added', {
                'barcode': barcode_data,
                'type': barcode_type,
                'producto': producto,
                'timestamp': datetime.utcnow().isoformat()
            })
            
            self.logger.info(f"Producto agregado desde código de barras: {nombre}")
            return self._producto_to_dict(producto)
            
        except Exception as e:
            self.logger.error(f"Error agregando producto desde código de barras: {e}")
            return None
    
    def update_product_stock_from_barcode(self, barcode_data: str, cantidad: int) -> bool:
        """
        Actualizar stock de producto usando código de barras
        
        Args:
            barcode_data: Código de barras
            cantidad: Cantidad a agregar (positivo) o restar (negativo)
            
        Returns:
            True si la operación fue exitosa
        """
        try:
            if cantidad == 0:
                return True
            
            barcode_data = BarcodeUtils.sanitize_barcode_input(barcode_data)
            if not barcode_data:
                raise ValidationError("Código de barras requerido")
            
            # Buscar producto
            producto = self.inventario_service.obtener_producto_por_codigo_barras(barcode_data)
            if not producto:
                raise ProductoNoEncontradoError(f"Producto no encontrado: {barcode_data}")
            
            # Actualizar stock
            exito = self.inventario_service.actualizar_stock(producto.id, cantidad)
            
            if exito:
                # Limpiar cache
                self._clear_cache()
                
                # Ejecutar callbacks
                self._execute_scan_callbacks('stock_updated', {
                    'barcode': barcode_data,
                    'producto': producto,
                    'cantidad': cantidad,
                    'new_stock': producto.stock + cantidad,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
                self.logger.info(f"Stock actualizado desde código: {producto.nombre} +{cantidad}")
            
            return exito
            
        except Exception as e:
            self.logger.error(f"Error actualizando stock desde código: {e}")
            return False
    
    def quick_scan_session(self) -> List[Dict]:
        """
        Realizar una sesión rápida de escaneo múltiple
        
        Returns:
            Lista de productos escaneados
        """
        try:
            if not self.barcode_service._running:
                raise ValidationError("El escaneo no está activo")
            
            productos_escaneados = []
            session_start = time.time()
            session_duration = 60  # 1 minuto por defecto
            
            self.logger.info("Iniciando sesión rápida de escaneo")
            
            while time.time() - session_start < session_duration:
                # Obtener resultado de escaneo
                result = self.barcode_service.get_latest_result(timeout=1.0)
                if result:
                    producto_info = self.scan_product_by_barcode(result.data)
                    if producto_info:
                        productos_escaneados.append(producto_info)
                        self.logger.info(f"Producto escaneado: {producto_info['nombre']}")
                
                time.sleep(0.5)  # Pequeña pausa para no sobrecargar
            
            self.logger.info(f"Sesión de escaneo completada: {len(productos_escaneados)} productos")
            return productos_escaneados
            
        except Exception as e:
            self.logger.error(f"Error en sesión de escaneo rápido: {e}")
            return []
    
    def batch_import_from_barcodes(self, barcode_list: List[Dict]) -> Dict:
        """
        Importar múltiples productos desde lista de códigos de barras
        
        Args:
            barcode_list: Lista de diccionarios con datos de productos
            
        Returns:
            Dict con resultados de la importación
        """
        try:
            resultados = {
                'total': len(barcode_list),
                'importados': 0,
                'fallidos': 0,
                'errores': []
            }
            
            self.logger.info(f"Iniciando importación masiva: {len(barcode_list)} productos")
            
            for i, item in enumerate(barcode_list):
                try:
                    barcode_data = item.get('barcode', '').strip()
                    nombre = item.get('nombre', '')
                    precio = float(item.get('precio', 0))
                    stock = int(item.get('stock', 0))
                    descripcion = item.get('descripcion', '')
                    categoria = item.get('categoria', '')
                    
                    # Importar producto
                    if self.add_product_from_barcode(
                        barcode_data, nombre, precio, stock, descripcion, categoria
                    ):
                        resultados['importados'] += 1
                    else:
                        resultados['fallidos'] += 1
                        resultados['errores'].append(f"Item {i+1}: No se pudo importar")
                        
                except Exception as e:
                    resultados['fallidos'] += 1
                    resultados['errores'].append(f"Item {i+1}: {str(e)}")
            
            self.logger.info(f"Importación completada: {resultados['importados']} importados, {resultados['fallidos']} fallidos")
            return resultados
            
        except Exception as e:
            self.logger.error(f"Error en importación masiva: {e}")
            return {'total': 0, 'importados': 0, 'fallidos': 0, 'errores': [str(e)]}
    
    def generate_barcode_labels(self, product_ids: List[str] = None, limit: int = 100) -> bytes:
        """
        Generar etiquetas con códigos de barras para productos
        
        Args:
            product_ids: Lista de IDs de productos (None para todos)
            limit: Límite de productos
            
        Returns:
            Bytes de la imagen con etiquetas
        """
        try:
            from .barcode_utils import BarcodePrinter
            
            # Obtener productos
            if product_ids:
                productos = []
                for pid in product_ids:
                    producto = self.inventario_service.obtener_producto(pid)
                    if producto and producto.codigo_barras:
                        productos.append(producto)
            else:
                # Obtener productos con código de barras
                todos = self.inventario_service.buscar_productos(solo_activos=True)[0]
                productos = [p for p in todos if p.codigo_barras][:limit]
            
            if not productos:
                raise ValidationError("No hay productos con códigos de barras")
            
            # Generar etiquetas
            printer = BarcodePrinter()
            labels_img = printer.generate_multiple_labels(
                [self._producto_to_dict(p) for p in productos]
            )
            
            # Convertir a bytes
            from io import BytesIO
            buffer = BytesIO()
            labels_img.save(buffer, format='PNG')
            return buffer.getvalue()
            
        except Exception as e:
            self.logger.error(f"Error generando etiquetas: {e}")
            return b""
    
    def get_barcode_statistics(self) -> Dict:
        """Obtener estadísticas de uso de códigos de barras"""
        try:
            # Estadísticas básicas
            stats = self._scan_stats.copy()
            
            # Calcular tasa de éxito
            total_scans = stats['successful_lookups'] + stats['failed_lookups']
            if total_scans > 0:
                stats['success_rate'] = stats['successful_lookups'] / total_scans
                stats['failure_rate'] = stats['failed_lookups'] / total_scans
            else:
                stats['success_rate'] = 0.0
                stats['failure_rate'] = 0.0
            
            # Tiempo de sesión
            session_time = time.time() - stats['scan_session_start']
            stats['session_duration_minutes'] = session_time / 60
            
            # Estadísticas de la base de datos
            productos = self.inventario_service.buscar_productos(solo_activos=True)[0]
            productos_con_codigo = len([p for p in productos if p.codigo_barras])
            stats['total_products'] = len(productos)
            stats['products_with_barcodes'] = productos_con_codigo
            stats['barcode_coverage'] = productos_con_codigo / len(productos) if productos else 0
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error obteniendo estadísticas: {e}")
            return {}
    
    def reset_statistics(self):
        """Reiniciar estadísticas de escaneo"""
        self._scan_stats = {
            'successful_lookups': 0,
            'failed_lookups': 0,
            'products_added': 0,
            'products_updated': 0,
            'scan_session_start': time.time()
        }
        self.logger.info("Estadísticas de escaneo reiniciadas")
    
    def _buscar_producto_con_cache(self, barcode_data: str):
        """Buscar producto usando cache"""
        current_time = time.time()
        
        # Limpiar cache si es muy viejo
        if current_time - self._cache_timestamp > self._cache_ttl:
            self._refresh_cache()
        
        # Buscar en cache
        return self._product_cache.get(barcode_data)
    
    def _refresh_cache(self):
        """Refrescar cache de productos"""
        try:
            productos = self.inventario_service.buscar_productos(solo_activos=True)[0]
            
            self._product_cache = {}
            for producto in productos:
                if producto.codigo_barras:
                    self._product_cache[producto.codigo_barras] = producto
            
            self._cache_timestamp = time.time()
            self.logger.info(f"Cache refrescado: {len(self._product_cache)} productos con código de barras")
            
        except Exception as e:
            self.logger.error(f"Error refrescando cache: {e}")
            self._product_cache = {}
            self._cache_timestamp = time.time()
    
    def _clear_cache(self):
        """Limpiar cache"""
        self._product_cache = {}
        self._cache_timestamp = 0
    
    def _producto_to_dict(self, producto) -> Dict:
        """Convertir objeto de producto a diccionario"""
        return {
            'id': producto.id,
            'nombre': producto.nombre,
            'precio': float(producto.precio),
            'stock': producto.stock,
            'codigo_barras': producto.codigo_barras,
            'descripcion': producto.descripcion,
            'categoria': producto.categoria,
            'activo': producto.activo,
            'fecha_creacion': producto.fecha_creacion.isoformat(),
            'fecha_actualizacion': producto.fecha_actualizacion.isoformat()
        }
    
    def _execute_scan_callbacks(self, event_type: str, data: Dict):
        """Ejecutar callbacks de escaneo"""
        for callback in self._scan_callbacks:
            try:
                callback(event_type, data)
            except Exception as e:
                self.logger.error(f"Error en callback de escaneo: {e}")


# Instancia global del servicio extendido
inventory_barcode_service = InventoryBarcodeService()