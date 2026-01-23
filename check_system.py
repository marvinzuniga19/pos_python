#!/usr/bin/env python3

import os
import sys

def check_dependencies():
    """Verificar que todas las dependencias estén disponibles"""
    print("🔍 Verificando dependencias del sistema...")
    
    # Lista de módulos críticos
    critical_modules = [
        ('customtkinter', 'customtkinter'),
        ('sqlalchemy', 'sqlalchemy'),
        ('bcrypt', 'bcrypt'),
        ('jwt', 'PyJWT'),
        ('pandas', 'pandas'),
        ('xlsxwriter', 'xlsxwriter'),
        ('schedule', 'schedule'),
        ('dotenv', 'python-dotenv')
    ]
    
    missing = []
    
    for module_name, package_name in critical_modules:
        try:
            __import__(module_name)
            print(f"✅ {package_name}")
        except ImportError:
            print(f"❌ {package_name} - NO INSTALADO")
            missing.append(package_name)
    
    if missing:
        print(f"\n❌ Faltan {len(missing)} dependencias:")
        for pkg in missing:
            print(f"   - {pkg}")
        print("\n📦 Instale las dependencias con:")
        print("   source venv/bin/activate")
        print("   pip install -r requirements.txt")
        return False
    
    print(f"✅ Todas las {len(critical_modules)} dependencias están instaladas")
    return True

def check_database():
    """Verificar configuración de base de datos SQLite"""
    print("\n🗄️  Verificando configuración de base de datos SQLite...")
    
    try:
        from config.settings import DATABASE_URL
        db_path = DATABASE_URL.replace('sqlite:///', '')
        
        print(f"📊 Base de datos: SQLite")
        print(f"📁 Ruta: {os.path.abspath(db_path)}")
        
        # Verificar que el archivo exista
        if os.path.exists(db_path):
            size = os.path.getsize(db_path)
            print(f"📏 Tamaño: {size} bytes")
            print("✅ Base de datos SQLite encontrada")
        else:
            print("📝 Base de datos no encontrada - será creada al iniciar")
        
        # Intentar conexión
        from sqlalchemy import create_engine
        engine = create_engine(DATABASE_URL)
        connection = engine.connect()
        connection.close()
        
        print("✅ Conexión a SQLite exitosa")
        return True
        
    except Exception as e:
        print(f"❌ Error conectando a SQLite: {str(e)}")
        print("\n🔧 La base de datos será creada automáticamente al iniciar")
        return True  # SQLite se crea automáticamente

def check_directories():
    """Verificar que los directorios necesarios existan"""
    print("\n📁 Verificando directorios...")
    
    required_dirs = [
        'reportes',
        'backups',
        'backups/diarios',
        'backups/semanales', 
        'backups/manuales'
    ]
    
    missing_dirs = []
    
    for dir_path in required_dirs:
        full_path = os.path.join(os.getcwd(), dir_path)
        if os.path.exists(full_path):
            print(f"✅ {dir_path}")
        else:
            print(f"❌ {dir_path} - NO EXISTE")
            missing_dirs.append(dir_path)
    
    if missing_dirs:
        print(f"\n📁 Creando {len(missing_dirs)} directorios faltantes...")
        for dir_path in missing_dirs:
            full_path = os.path.join(os.getcwd(), dir_path)
            os.makedirs(full_path, exist_ok=True)
            print(f"📁 Creado: {dir_path}")
    
    return len(missing_dirs) == 0

def main():
    """Función principal de verificación"""
    print("🚀 Sistema POS v2.0 - Verificación de Instalación (SQLite)")
    print("=" * 60)
    
    all_ok = True
    
    # Verificar dependencias
    if not check_dependencies():
        all_ok = False
    
    # Verificar base de datos
    if not check_database():
        all_ok = False
    
    # Verificar directorios
    if not check_directories():
        all_ok = False
    
    print("\n" + "=" * 60)
    
    if all_ok:
        print("✅ Sistema está listo para iniciar!")
        print("\n🚀 Para iniciar la aplicación:")
        print("   ./start.sh")
        print("   o")
        print("   python3 main.py")
    else:
        print("❌ Hay problemas que deben resolverse antes de iniciar")
        print("\n🔧 Para instalación completa:")
        print("   ./install.sh")
    
    print("\n🔑 Acceso por defecto:")
    print("   Usuario: admin")
    print("   Contraseña: admin123")
    print("\n📁 Base de datos:")
    print("   ./pos_system.db (SQLite)")

if __name__ == "__main__":
    main()