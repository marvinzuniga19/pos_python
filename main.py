#!/usr/bin/env python3

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pos_system.ui.main_window import MainWindow

if __name__ == "__main__":
    try:
        import customtkinter as ctk
        import tkinter as tk
        from tkinter import messagebox
        from tkinter import ttk
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        app = MainWindow()
        app.mainloop()
        
    except ImportError as e:
        print(f"Error: No se pudo importar customtkinter. {e}")
        print("Por favor instale la dependencia con: pip install customtkinter")
        sys.exit(1)
    except Exception as e:
        print(f"Error al iniciar la aplicación: {e}")
        sys.exit(1)