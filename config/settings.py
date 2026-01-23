import os
from dotenv import load_dotenv

load_dotenv()

# Usar SQLite para simplicidad local
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./pos_system.db')

DATABASE_CONFIG = {
    'database_url': DATABASE_URL
}

# Configuración de JWT
JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRE_HOURS = 24

# Configuración de impuestos
IVA_PORCENTAJE = 15.0

# Configuración de backups
BACKUP_DIR = os.getenv('BACKUP_DIR', 'backups')
BACKUP_SCHEDULE_DAYS = 7  # días para retener backups

# Configuración de la aplicación
APP_NAME = "Sistema de Punto de Venta"
APP_VERSION = "2.0.0"