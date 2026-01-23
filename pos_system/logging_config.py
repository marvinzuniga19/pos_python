"""
Configuración centralizada de logging para el Sistema POS
"""
import logging
import sys
import os
from datetime import datetime
from typing import Optional


class POSLogger:
    """Logger personalizado para el Sistema POS"""
    
    _instance: Optional['POSLogger'] = None
    _logger: Optional[logging.Logger] = None
    
    def __new__(cls) -> 'POSLogger':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._logger is None:
            self._setup_logging()
    
    def _setup_logging(self):
        """Configurar el sistema de logging"""
        # Crear directorio de logs si no existe
        log_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
        os.makedirs(log_dir, exist_ok=True)
        
        # Nombre del archivo de log con fecha
        log_file = os.path.join(log_dir, f"pos_system_{datetime.now().strftime('%Y%m%d')}.log")
        
        # Configurar formato detallado
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Configurar handlers
        handlers = [
            # File handler para logs persistentes
            logging.FileHandler(log_file, encoding='utf-8'),
            # Console handler para desarrollo
            logging.StreamHandler(sys.stdout)
        ]
        
        # Configurar nivel según environment
        log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
        numeric_level = getattr(logging, log_level, logging.INFO)
        
        # Configurar logger raíz
        self._logger = logging.getLogger('pos_system')
        self._logger.setLevel(numeric_level)
        
        # Evitar duplicación de handlers
        if not self._logger.handlers:
            for handler in handlers:
                handler.setFormatter(formatter)
                self._logger.addHandler(handler)
    
    @classmethod
    def get_logger(cls, name: str = 'pos_system') -> logging.Logger:
        """Obtener logger para un módulo específico"""
        pos_logger = cls()
        return logging.getLogger(f'pos_system.{name}')
    
    def set_level(self, level: str):
        """Cambiar nivel de logging dinámicamente"""
        numeric_level = getattr(logging, level.upper(), logging.INFO)
        self._logger.setLevel(numeric_level)


# Instancia global del logger
pos_logger = POSLogger()


def setup_logging():
    """Función de conveniencia para inicializar logging"""
    return pos_logger


def get_logger(name: str = 'main') -> logging.Logger:
    """Obtener logger para uso en módulos"""
    return POSLogger.get_logger(name)


# Decorador para logging automático de funciones
def log_function_call(logger: Optional[logging.Logger] = None):
    """Decorator para logging automático de entrada/salida de funciones"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            func_logger = logger or get_logger(func.__module__)
            
            # Log de entrada
            func_logger.debug(f"Entrando a {func.__name__} con args={args}, kwargs={kwargs}")
            
            try:
                result = func(*args, **kwargs)
                func_logger.debug(f"Saliendo de {func.__name__} con resultado: {result}")
                return result
            except Exception as e:
                func_logger.error(f"Error en {func.__name__}: {str(e)}", exc_info=True)
                raise
                
        return wrapper
    return decorator


# Configuración específica para diferentes módulos
MODULE_LOG_LEVELS = {
    'pos_system.database': 'WARNING',  # Menos verboso para DB
    'pos_system.ui': 'INFO',           # Información de UI
    'pos_system.services': 'INFO',     # Servicios principales
    'pos_system.auth': 'INFO',         # Autenticación
    'pos_system.ventas': 'INFO',       # Ventas
    'pos_system.inventario': 'INFO',   # Inventario
}


def configure_module_logging():
    """Configurar niveles específicos por módulo"""
    for module, level in MODULE_LOG_LEVELS.items():
        logger = logging.getLogger(module)
        numeric_level = getattr(logging, level.upper(), logging.INFO)
        logger.setLevel(numeric_level)


# Inicializar configuración de módulos automáticamente
configure_module_logging()