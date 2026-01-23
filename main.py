#!/usr/bin/env python3

import sys
import os

# Agregar ruta del proyecto al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Activar virtual environment si existe
venv_path = os.path.join(os.path.dirname(__file__), 'venv', 'bin', 'activate_this.py')
if os.path.exists(venv_path):
    exec(open(venv_path).read(), {'__file__': venv_path})

def check_and_setup_database():
    """Verificar y configurar base de datos SQLite"""
    db_path = os.path.join(os.path.dirname(__file__), 'pos_system.db')
    
    if not os.path.exists(db_path):
        print("🗄️  Base de datos no encontrada. Creando...")
        try:
            # Importar y crear tablas
            from config.database import create_tables, SessionLocal
            create_tables()
            
            # Ejecutar migración inicial
            from database.migration import run_migration
            run_migration()
            
            print("✅ Base de datos SQLite creada exitosamente")
        except Exception as e:
            print(f"❌ Error creando base de datos: {str(e)}")
            return False
    else:
        print("✅ Base de datos SQLite encontrada")
    
    return True

def main():
    try:
        # Verificar configuración de base de datos
        if not check_and_setup_database():
            print("❌ Error en configuración de base de datos")
            sys.exit(1)
        
        import customtkinter as ctk
        import tkinter as tk
        from tkinter import messagebox
        from tkinter import ttk
        
        # Configurar apariencia
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # Importar y crear ventana principal
        from pos_system.ui.main_window import MainWindow
        
        app = MainWindow()
        app.mainloop()
        
    except ImportError as e:
        print(f"Error: No se pudo importar customtkinter. {e}")
        print("Por favor instale la dependencia con:")
        print("  source venv/bin/activate")
        print("  pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"Error al iniciar la aplicación: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()