import customtkinter as ctk
from tkinter import messagebox, Toplevel
from datetime import datetime

from pos_system.services.auth import auth_manager

class LoginWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        
        self.parent = parent
        self.title("Inicio de Sesión - Sistema POS")
        self.geometry("400x500")
        self.resizable(False, False)
        
        # Centrar ventana
        self.center_window()
        
        # Configuración de estilo
        self.setup_ui()
        
        # Variable para guardar usuario actual
        self.current_user = None
    
    def center_window(self):
        """Centrar ventana en pantalla"""
        try:
            self.update_idletasks()
            width = self.winfo_width()
            height = self.winfo_height()
            x = (self.winfo_screenwidth() // 2) - (width // 2)
            y = (self.winfo_screenheight() // 2) - (height // 2)
            self.geometry(f'{width}x{height}+{x}+{y}')
        except Exception as e:
            print(f"Error centering window: {e}")
    
    def setup_ui(self):
        """Configurar interfaz de login"""
        # Frame principal
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(padx=20, pady=20, fill="both", expand=True)
        
        # Logo/Título
        title_label = ctk.CTkLabel(
            main_frame, 
            text="🏪 Sistema POS", 
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title_label.pack(pady=(20, 30))
        
        subtitle_label = ctk.CTkLabel(
            main_frame,
            text="Iniciar Sesión",
            font=ctk.CTkFont(size=16)
        )
        subtitle_label.pack(pady=(0, 20))
        
        # Frame del formulario
        form_frame = ctk.CTkFrame(main_frame)
        form_frame.pack(padx=20, pady=10, fill="x")
        
        # Username
        username_label = ctk.CTkLabel(form_frame, text="Usuario:")
        username_label.pack(pady=(15, 5), anchor="w", padx=20)
        
        self.username_entry = ctk.CTkEntry(
            form_frame,
            placeholder_text="Ingrese su usuario",
            width=300,
            height=35
        )
        self.username_entry.pack(pady=(0, 15), padx=20)
        
        # Password
        password_label = ctk.CTkLabel(form_frame, text="Contraseña:")
        password_label.pack(pady=(0, 5), anchor="w", padx=20)
        
        self.password_entry = ctk.CTkEntry(
            form_frame,
            placeholder_text="Ingrese su contraseña",
            width=300,
            height=35,
            show="*"
        )
        self.password_entry.pack(pady=(0, 20), padx=20)
        
        # Recordar usuario
        self.remember_var = ctk.BooleanVar()
        remember_check = ctk.CTkCheckBox(
            form_frame,
            text="Recordar usuario",
            variable=self.remember_var
        )
        remember_check.pack(pady=(0, 10))
        
        # Botones
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(pady=20, fill="x")
        
        self.login_button = ctk.CTkButton(
            button_frame,
            text="Iniciar Sesión",
            command=self.safe_login,
            width=200,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.login_button.pack(pady=10)
        
        self.exit_button = ctk.CTkButton(
            button_frame,
            text="Salir",
            command=self.exit_app,
            width=200,
            height=35,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.exit_button.pack(pady=5)
        
        # Info footer
        info_label = ctk.CTkLabel(
            main_frame,
            text="v2.0 - Sistema Comercial",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        info_label.pack(pady=(10, 0))
        
        # Configurar eventos de forma segura
        self.setup_key_bindings()
        
        # Focus en username
        try:
            self.username_entry.focus_set()
        except Exception as e:
            print(f"Error setting focus: {e}")
    
    def setup_key_bindings(self):
        """Configurar atajos de teclado de forma segura"""
        try:
            self.bind('<Return>', lambda event: self.safe_login())
        except Exception as e:
            print(f"Error binding Return key: {e}")
    
    def safe_login(self):
        """Procesar login con manejo de errores"""
        try:
            self.login()
        except Exception as e:
            print(f"Error en login: {e}")
            messagebox.showerror("Error", f"Error inesperado al iniciar sesión: {str(e)}")
    
    def login(self):
        """Procesar login"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Por favor ingrese usuario y contraseña")
            return
        
        # Deshabilitar botón temporalmente
        try:
            self.login_button.configure(state="disabled", text="Verificando...")
        except Exception as e:
            print(f"Error disabling button: {e}")
            return
        
        self.update()
        
        try:
            # Autenticar usuario
            user_data = auth_manager.authenticate_user(username, password)
            
            if user_data:
                # Actualizar último acceso
                auth_manager.update_last_access(user_data['id'])
                
                # Guardar usuario actual
                self.current_user = user_data
                
                # Mostrar mensaje de éxito
                messagebox.showinfo(
                    "Bienvenido", 
                    f"¡Hola {user_data['nombre_completo']}!\nRol: {user_data['rol'].title()}"
                )
                
                # Cerrar ventana de login y mostrar principal
                self.parent.current_user = user_data
                self.destroy()
                self.parent.deiconify()
                self.parent.setup_ui_with_auth()
                
            else:
                messagebox.showerror("Error de Acceso", "Usuario o contraseña incorrectos")
                self.password_entry.delete(0, 'end')
                self.password_entry.focus_set()
        
        except Exception as e:
            messagebox.showerror("Error", f"Error al iniciar sesión: {str(e)}")
        
        finally:
            # Rehabilitar botón
            try:
                self.login_button.configure(state="normal", text="Iniciar Sesión")
            except Exception as e:
                print(f"Error enabling button: {e}")
    
    def exit_app(self):
        """Salir de la aplicación"""
        if messagebox.askyesno("Salir", "¿Está seguro que desea salir del sistema?"):
            self.parent.quit()
    
    def show_create_user_dialog(self):
        """Mostrar diálogo para crear usuario (solo primera vez)"""
        dialog = CreateUserDialog(self)
        self.wait_window(dialog)


class CreateUserDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        
        self.title("Crear Usuario Administrador")
        self.geometry("450x600")
        self.resizable(False, False)
        
        self.center_window()
        self.setup_ui()
    
    def center_window(self):
        try:
            self.update_idletasks()
            width = self.winfo_width()
            height = self.winfo_height()
            x = (self.winfo_screenwidth() // 2) - (width // 2)
            y = (self.winfo_screenheight() // 2) - (height // 2)
            self.geometry(f'{width}x{height}+{x}+{y}')
        except Exception as e:
            print(f"Error centering dialog: {e}")
    
    def setup_ui(self):
        """Configurar interfaz de creación de usuario"""
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(padx=20, pady=20, fill="both", expand=True)
        
        # Título
        title_label = ctk.CTkLabel(
            main_frame,
            text="Crear Usuario Administrador",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title_label.pack(pady=(10, 20))
        
        # Información
        info_label = ctk.CTkLabel(
            main_frame,
            text="Es la primera vez que inicia el sistema.\nCree el usuario administrador principal.",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        info_label.pack(pady=(0, 20))
        
        # Frame del formulario
        form_frame = ctk.CTkFrame(main_frame)
        form_frame.pack(padx=20, pady=10, fill="x")
        
        # Campos del formulario
        fields = [
            ("Nombre Completo:", "nombre_entry"),
            ("Email:", "email_entry"),
            ("Usuario:", "username_entry"),
            ("Contraseña:", "password_entry"),
            ("Confirmar Contraseña:", "confirm_password_entry")
        ]
        
        self.entries = {}
        for label_text, entry_name in fields:
            label = ctk.CTkLabel(form_frame, text=label_text)
            label.pack(pady=(10, 5), anchor="w", padx=20)
            
            if "password" in entry_name:
                entry = ctk.CTkEntry(form_frame, width=350, height=35, show="*")
            else:
                entry = ctk.CTkEntry(form_frame, width=350, height=35)
            
            entry.pack(pady=(0, 10), padx=20)
            self.entries[entry_name] = entry
        
        # Botones
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(pady=20)
        
        create_button = ctk.CTkButton(
            button_frame,
            text="Crear Usuario",
            command=self.safe_create_user,
            width=150,
            height=40
        )
        create_button.pack(side="left", padx=10)
        
        cancel_button = ctk.CTkButton(
            button_frame,
            text="Cancelar",
            command=self.destroy,
            width=150,
            height=40,
            fg_color="gray"
        )
        cancel_button.pack(side="left", padx=10)
    
    def safe_create_user(self):
        """Crear usuario con manejo de errores"""
        try:
            self.create_user()
        except Exception as e:
            print(f"Error creando usuario: {e}")
            messagebox.showerror("Error", f"Error inesperado al crear usuario: {str(e)}")
    
    def create_user(self):
        """Crear nuevo usuario administrador"""
        # Obtener datos del formulario
        nombre_completo = self.entries['nombre_entry'].get().strip()
        email = self.entries['email_entry'].get().strip()
        username = self.entries['username_entry'].get().strip()
        password = self.entries['password_entry'].get()
        confirm_password = self.entries['confirm_password_entry'].get()
        
        # Validaciones básicas
        if not all([nombre_completo, email, username, password, confirm_password]):
            messagebox.showerror("Error", "Todos los campos son obligatorios")
            return
        
        if password != confirm_password:
            messagebox.showerror("Error", "Las contraseñas no coinciden")
            return
        
        if len(password) < 6:
            messagebox.showerror("Error", "La contraseña debe tener al menos 6 caracteres")
            return
        
        if "@" not in email or "." not in email:
            messagebox.showerror("Error", "Email inválido")
            return
        
        # Crear usuario
        if auth_manager.create_user(username, password, email, "admin", nombre_completo):
            messagebox.showinfo(
                "Éxito", 
                f"Usuario administrador creado:\n\nNombre: {nombre_completo}\nUsuario: {username}\n\nAhora puede iniciar sesión."
            )
            self.destroy()
        else:
            messagebox.showerror("Error", "No se pudo crear el usuario. Puede que ya exista.")