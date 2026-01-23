#!/usr/bin/env python3

import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def check_sqlite_installation():
    """Check if SQLite is properly set up"""
    print("🔍 Verificación de instalación SQLite...")
    
    try:
        from config.database import SessionLocal, create_tables
        from config.settings import DATABASE_URL
        
        print(f"📊 Base de datos: SQLite")
        print(f"📁 Ruta: {os.path.abspath('pos_system.db')}")
        
        # Create tables if they don't exist
        create_tables()
        
        # Test connection
        db = SessionLocal()
        db.close()
        
        print("✅ SQLite configurado correctamente")
        return True
        
    except Exception as e:
        print(f"❌ Error en SQLite: {str(e)}")
        return False

def test_migration():
    """Test data migration"""
    print("\n🔄 Verificando migración de datos...")
    
    try:
        from config.database import SessionLocal, Usuario, Producto, ConfiguracionImpuestos
        
        db = SessionLocal()
        
        # Check if admin user exists
        admin_user = db.query(Usuario).filter(Usuario.rol == 'admin').first()
        if admin_user:
            print("✅ Usuario admin encontrado")
        else:
            print("❌ Usuario admin no encontrado")
            return False
        
        # Check if products exist
        products_count = db.query(Producto).count()
        if products_count > 0:
            print(f"✅ {products_count} productos encontrados")
        else:
            print("❌ No hay productos")
            return False
        
        # Check if tax config exists
        tax_config = db.query(ConfiguracionImpuestos).first()
        if tax_config:
            print(f"✅ Configuración de impuestos: {tax_config.porcentaje}%")
        else:
            print("❌ Configuración de impuestos no encontrada")
            return False
        
        db.close()
        print("✅ Migración verificada exitosamente")
        return True
        
    except Exception as e:
        print(f"❌ Error en verificación: {str(e)}")
        return False

def test_app_startup():
    """Test application startup"""
    print("\n🚀 Verificando inicio de aplicación...")
    
    try:
        # Test UI components
        import customtkinter as ctk
        print("✅ CustomTkinter importado")
        
        # Test authentication
        from pos_system.services.auth import auth_manager
        print("✅ Sistema de autenticación importado")
        
        # Test Excel reports
        from pos_system.services.excel_reports import excel_generator
        print("✅ Sistema de reportes importado")
        
        print("✅ Componentes de aplicación listos")
        return True
        
    except Exception as e:
        print(f"❌ Error en componentes: {str(e)}")
        return False

def main():
    print("🧪 Sistema POS v2.0 - Pruebas Completas")
    print("=" * 50)
    
    all_ok = True
    
    # Test SQLite installation
    if not check_sqlite_installation():
        all_ok = False
    
    # Test migration
    if not test_migration():
        all_ok = False
    
    # Test app startup
    if not test_app_startup():
        all_ok = False
    
    print("\n" + "=" * 50)
    
    if all_ok:
        print("🎉 Todas las pruebas pasaron exitosamente!")
        print("\n🚀 Sistema listo para producción:")
        print("   ./start.sh")
        print("\n🔑 Credenciales por defecto:")
        print("   Usuario: admin")
        print("   Contraseña: admin123")
        print("\n📊 Base de datos:")
        print("   pos_system.db (SQLite)")
    else:
        print("❌ Algunas pruebas fallaron")
        print("\n🔧 Para corrección:")
        print("   ./install.sh")

if __name__ == "__main__":
    main()