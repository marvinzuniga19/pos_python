#!/bin/bash

# Script de instalación para Sistema POS v2.0 - Versión SQLite
echo "🚀 Instalando Sistema de Punto de Venta v2.0 (SQLite)"

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 no está instalado. Por favor instale Python 3.7+"
    exit 1
fi

# Crear virtual environment
echo "📦 Creando entorno virtual..."
python3 -m venv venv

# Activar virtual environment
echo "🔧 Activando entorno virtual..."
source venv/bin/activate

# Actualizar pip
echo "⬆️  Actualizando pip..."
pip install --upgrade pip

# Instalar dependencias
echo "📚 Instalando dependencias Python..."
pip install -r requirements.txt

# Crear archivo .env
echo "⚙️  Creando configuración..."
cat > .env << EOF
# Configuración de Base de Datos SQLite
DATABASE_URL=sqlite:///./pos_system.db

# Configuración de JWT
JWT_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")

# Configuración de Backups
BACKUP_DIR=backups

# Configuración de Impuestos
IVA_PORCENTAJE=15.0
EOF

# Crear directorios necesarios
echo "📁 Creando directorios..."
mkdir -p reportes
mkdir -p backups
mkdir -p backups/diarios
mkdir -p backups/semanales
mkdir -p backups/manuales
mkdir -p backup/json_data

# Crear scripts de inicio
echo "📜 Creando scripts de inicio..."
cat > start.sh << 'EOF'
#!/bin/bash
echo "🚀 Iniciando Sistema POS..."
cd "$(dirname "$0")"
source venv/bin/activate
python3 main.py
EOF
chmod +x start.sh

cat > backup.sh << 'EOF'
#!/bin/bash
echo "💾 Creando backup manual..."
cd "$(dirname "$0")"
source venv/bin/activate
python3 database/backup.py create
EOF
chmod +x backup.sh

# Crear base de datos inicial
echo "🗄️  Creando base de datos SQLite..."
source venv/bin/activate
python3 -c "
from config.database import create_tables
create_tables()
print('✅ Tablas creadas')
"

# Ejecutar migración
echo "🔄 Ejecutando migración de datos..."
source venv/bin/activate
python3 database/migration.py

echo ""
echo "✅ Instalación completada!"
echo ""
echo "📋 Resumen:"
echo "   ✅ Base de datos SQLite configurada"
echo "   ✅ Dependencias instaladas"
echo "   ✅ Scripts de inicio creados"
echo "   ✅ Directorios creados"
echo "   ✅ Datos de prueba migrados"
echo ""
echo "🚀 Para iniciar la aplicación:"
echo "   ./start.sh"
echo ""
echo "💾 Para crear backup:"
echo "   ./backup.sh"
echo ""
echo "📚 Comandos útiles:"
echo "   ./start.sh              - Iniciar aplicación"
echo "   ./backup.sh             - Crear backup manual"
echo "   python3 database/backup.py list - Listar backups"
echo ""
echo "🔐 Usuario por defecto:"
echo "   Usuario: admin"
echo "   Contraseña: admin123"
echo ""
echo "📁 Archivo de base de datos:"
echo "   ./pos_system.db"
echo ""
echo "⚠️  IMPORTANTE: Cambie la contraseña del administrador"