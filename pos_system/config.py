"""
Configuración segura del Sistema POS
Management de secrets y variables de entorno
"""
import os
import secrets
from typing import Optional, Dict, Any
from pathlib import Path


class ConfigError(Exception):
    """Error de configuración"""
    pass


class POSConfig:
    """Configuración centralizada y segura del Sistema POS"""
    
    _instance: Optional['POSConfig'] = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls) -> 'POSConfig':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._config:
            self._load_config()
    
    def _load_config(self):
        """Cargar configuración desde variables de entorno y archivos .env"""
        # Cargar variables de entorno desde .env si existe
        env_path = Path(__file__).parent.parent.parent / '.env'
        if env_path.exists():
            try:
                with open(env_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        if '=' in line and not line.startswith('#'):
                            key, value = line.strip().split('=', 1)
                            os.environ[key] = value
            except Exception as e:
                print(f"Advertencia: No se pudo cargar .env: {e}")
        
        # Configuración de base de datos
        self._config['DATABASE_URL'] = self._get_required_env('DATABASE_URL', 'sqlite:///./pos_system.db')
        
        # Configuración de seguridad - requerida en producción
        self._config['JWT_SECRET_KEY'] = self._get_required_env('JWT_SECRET_KEY')
        self._config['JWT_EXPIRE_HOURS'] = int(os.getenv('JWT_EXPIRE_HOURS', '24'))
        
        # Configuración de impuestos
        self._config['IVA_PORCENTAJE'] = float(os.getenv('IVA_PORCENTAJE', '15.0'))
        
        # Configuración de logging
        self._config['LOG_LEVEL'] = os.getenv('LOG_LEVEL', 'INFO')
        self._config['LOG_FILE'] = os.getenv('LOG_FILE', 'pos_system.log')
        
        # Configuración de archivos
        self._config['BACKUP_DIR'] = os.getenv('BACKUP_DIR', 'backups')
        self._config['FACTURAS_DIR'] = os.getenv('FACTURAS_DIR', 'facturas')
        self._config['REPORTES_DIR'] = os.getenv('REPORTES_DIR', 'reportes')
        
        # Configuración de UI
        self._config['UI_THEME'] = os.getenv('UI_THEME', 'dark')
        self._config['UI_COLOR_THEME'] = os.getenv('UI_COLOR_THEME', 'blue')
        
        # Configuración de paginación
        self._config['DEFAULT_PAGE_SIZE'] = int(os.getenv('DEFAULT_PAGE_SIZE', '50'))
        self._config['MAX_PAGE_SIZE'] = int(os.getenv('MAX_PAGE_SIZE', '200'))
        
        # Configuración de stock
        self._config['STOCK_WARNING_THRESHOLD'] = int(os.getenv('STOCK_WARNING_THRESHOLD', '10'))
        self._config['STOCK_CRITICAL_THRESHOLD'] = int(os.getenv('STOCK_CRITICAL_THRESHOLD', '5'))
        
        # Configuración de facturación
        self._config['FACTURA_PREFIJO'] = os.getenv('FACTURA_PREFIJO', 'FAC')
        self._config['EMPRESA_NOMBRE'] = os.getenv('EMPRESA_NOMBRE', 'Sistema POS v2.0')
        self._config['EMPRESA_DIRECCION'] = os.getenv('EMPRESA_DIRECCION', 'Calle Principal #123')
        self._config['EMPRESA_TELEFONO'] = os.getenv('EMPRESA_TELEFONO', '(505) 1234-5678')
        self._config['EMPRESA_EMAIL'] = os.getenv('EMPRESA_EMAIL', 'info@empresa.com')
        self._config['EMPRESA_NIT'] = os.getenv('EMPRESA_NIT', '123.456.789-0')
        
        # Validaciones iniciales
        self._validate_config()
    
    def _get_required_env(self, key: str, default: Optional[str] = None) -> str:
        """Obtener variable de entorno requerida o generar si es secret"""
        value = os.getenv(key)
        
        if not value:
            if default is not None:
                # Para variables con valor por defecto
                return default
            elif 'SECRET' in key or 'KEY' in key:
                # Generar automáticamente si es un secret y no hay default
                if 'development' in os.getenv('ENVIRONMENT', 'development').lower():
                    print(f"Advertencia: {key} no encontrado, generando automáticamente para desarrollo")
                    return self._generate_secure_secret()
                else:
                    raise ConfigError(f"{key} es requerido en producción")
            else:
                raise ConfigError(f"{key} es requerido")
        
        return value
    
    def _generate_secure_secret(self) -> str:
        """Generar un secret seguro automáticamente"""
        return secrets.token_urlsafe(32)
    
    def _validate_config(self):
        """Validar configuración cargada"""
        # Validar que los porcentajes sean válidos
        if not (0 <= self._config['IVA_PORCENTAJE'] <= 100):
            raise ConfigError("IVA_PORCENTAJE debe estar entre 0 y 100")
        
        # Validar tamaños de página
        if self._config['DEFAULT_PAGE_SIZE'] <= 0:
            raise ConfigError("DEFAULT_PAGE_SIZE debe ser mayor a 0")
        
        if self._config['MAX_PAGE_SIZE'] <= 0:
            raise ConfigError("MAX_PAGE_SIZE debe ser mayor a 0")
        
        # Validar JWT expire hours
        if self._config['JWT_EXPIRE_HOURS'] <= 0:
            raise ConfigError("JWT_EXPIRE_HOURS debe ser mayor a 0")
        
        # Validar thresholds de stock
        if self._config['STOCK_CRITICAL_THRESHOLD'] >= self._config['STOCK_WARNING_THRESHOLD']:
            raise ConfigError("STOCK_CRITICAL_THRESHOLD debe ser menor que STOCK_WARNING_THRESHOLD")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Obtener valor de configuración"""
        return self._config.get(key, default)
    
    def get_database_url(self) -> str:
        """Obtener URL de base de datos"""
        return self._config['DATABASE_URL']
    
    def get_jwt_secret(self) -> str:
        """Obtener secret para JWT"""
        return self._config['JWT_SECRET_KEY']
    
    def get_jwt_expire_hours(self) -> int:
        """Obtener expiración JWT en horas"""
        return self._config['JWT_EXPIRE_HOURS']
    
    def get_iva_porcentaje(self) -> float:
        """Obtener porcentaje de IVA"""
        return self._config['IVA_PORCENTAJE']
    
    def get_log_level(self) -> str:
        """Obtener nivel de logging"""
        return self._config['LOG_LEVEL']
    
    def get_empresa_info(self) -> Dict[str, str]:
        """Obtener información de la empresa"""
        return {
            'nombre': self._config['EMPRESA_NOMBRE'],
            'direccion': self._config['EMPRESA_DIRECCION'],
            'telefono': self._config['EMPRESA_TELEFONO'],
            'email': self._config['EMPRESA_EMAIL'],
            'nit': self._config['EMPRESA_NIT']
        }
    
    def is_development(self) -> bool:
        """Verificar si estamos en modo desarrollo"""
        return os.getenv('ENVIRONMENT', 'development').lower() == 'development'
    
    def is_production(self) -> bool:
        """Verificar si estamos en modo producción"""
        return os.getenv('ENVIRONMENT', 'development').lower() == 'production'
    
    def create_env_template(self, file_path: str = '.env.template'):
        """Crear template de archivo .env"""
        template_content = """# Configuración del Sistema POS v2.0

# Entorno: development, staging, production
ENVIRONMENT=development

# Base de datos
DATABASE_URL=sqlite:///./pos_system.db

# Seguridad (REQUERIDO en producción)
JWT_SECRET_KEY=your-secret-key-change-in-production
JWT_EXPIRE_HOURS=24

# Impuestos
IVA_PORCENTAJE=15.0

# Logging
LOG_LEVEL=INFO
LOG_FILE=pos_system.log

# Directorios
BACKUP_DIR=backups
FACTURAS_DIR=facturas
REPORTES_DIR=reportes

# UI
UI_THEME=dark
UI_COLOR_THEME=blue

# Paginación
DEFAULT_PAGE_SIZE=50
MAX_PAGE_SIZE=200

# Stock
STOCK_WARNING_THRESHOLD=10
STOCK_CRITICAL_THRESHOLD=5

# Facturación
FACTURA_PREFIJO=FAC

# Datos de empresa
EMPRESA_NOMBRE=Sistema POS v2.0
EMPRESA_DIRECCION=Calle Principal #123
EMPRESA_TELEFONO=(505) 1234-5678
EMPRESA_EMAIL=info@empresa.com
EMPRESA_NIT=123.456.789-0
"""
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(template_content)
            print(f"Template de configuración creado en: {file_path}")
        except Exception as e:
            print(f"Error creando template: {e}")
    
    def validate_production_config(self) -> bool:
        """Validar que la configuración es segura para producción"""
        errors = []
        
        # Validar secrets seguros
        if self.get_jwt_secret() == 'your-secret-key-change-in-production':
            errors.append("JWT_SECRET_KEY no es seguro para producción")
        
        # Validar nivel de logging apropiado
        if self.get_log_level() == 'DEBUG':
            errors.append("LOG_LEVEL=DEBUG no es apropiado para producción")
        
        # Validar que no estemos usando SQLite en producción (opcional)
        if self.get_database_url().startswith('sqlite'):
            print("Advertencia: SQLite no es recomendado para producción a gran escala")
        
        if errors:
            print("Errores de configuración de producción:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True


# Instancia global de configuración
config = POSConfig()


def get_config() -> POSConfig:
    """Obtener instancia de configuración"""
    return config


# Funciones de conveniencia
def get_database_url() -> str:
    return config.get_database_url()


def get_jwt_secret() -> str:
    return config.get_jwt_secret()


def get_iva_porcentaje() -> float:
    return config.get_iva_porcentaje()