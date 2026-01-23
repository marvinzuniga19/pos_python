"""
Excepciones personalizadas para el Sistema POS
"""


class POSError(Exception):
    """Excepción base para el Sistema POS"""
    pass


class ValidationError(POSError):
    """Error de validación de datos"""
    pass


class StockInsuficienteError(POSError):
    """Error cuando no hay stock suficiente para una operación"""
    pass


class ProductoNoEncontradoError(POSError):
    """Error cuando un producto no existe"""
    pass


class VentaNoEncontradaError(POSError):
    """Error cuando una venta no existe"""
    pass


class AuthenticationError(POSError):
    """Error de autenticación"""
    pass


class AuthorizationError(POSError):
    """Error de autorización/permisos"""
    pass


class DatabaseError(POSError):
    """Error en operaciones de base de datos"""
    pass


class ConfiguracionError(POSError):
    """Error en configuración del sistema"""
    pass


class FacturacionError(POSError):
    """Error en generación de facturas"""
    pass


class ReporteError(POSError):
    """Error en generación de reportes"""
    pass