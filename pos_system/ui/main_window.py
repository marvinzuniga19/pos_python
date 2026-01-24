import customtkinter as ctk
from typing import Dict, Any
import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from datetime import date, datetime
import threading
import os

from ..services.inventario_sql import InventarioManager
from ..services.ventas_sql import VentasManager
from ..services.reportes import ReportesManager
from ..services.auth import auth_manager
from ..services.invoice_generator import invoice_generator
from ..services.inventario_barcode import inventory_barcode_service
from ..ui.login_window import LoginWindow
from ..ui.invoice_dialog import InvoiceDialog
from ..ui.barcode_scanner import BarcodeScanDialog
from ..ui.inventario_barcode_frame import InventarioBarcodeFrame
from config.settings import IVA_PORCENTAJE


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Sistema de Punto de Venta v2.1 - 📷 con Códigos de Barras")
        self.geometry("1200x700")
        self.configure_window()
        
        # Configurar atajos de teclado (se agregará después del método principal)
        
        self.current_user = None
        
        # Ocultar ventana principal hasta login
        self.withdraw()
        
        # Iniciar ventana de login
        self.login_window = LoginWindow(self)
    
    def setup_ui_with_auth(self):
        """Configurar UI después de autenticación exitosa"""
        if not self.current_user:
            messagebox.showerror("Error", "No hay usuario autenticado")
            self.quit()
            return
        
        # Inicializar managers (versión SQL)
        self.inventario_manager = InventarioManager()
        self.ventas_manager = VentasManager()
        self.reportes_manager = ReportesManager(self.inventario_manager, self.ventas_manager)
        
        # Inicializar servicios de códigos de barras
        self.barcode_service = inventory_barcode_service
        self.barcode_sql_service = self.barcode_service  # Alias para consistencia
        
        self.setup_ui()
        self.setup_keyboard_shortcuts()
        self.actualizar_metricas_inicial()
        
        # Mostrar info de usuario
        self.mostrar_info_usuario()
    
    def mostrar_info_usuario(self):
        """Mostrar información del usuario actual"""
        if self.current_user:
            user_info = f"👤 {self.current_user['nombre_completo']} ({self.current_user['rol'].title()})"
            if hasattr(self, 'user_label'):
                self.user_label.configure(text=user_info)
    
    def logout(self):
        """Cerrar sesión"""
        if messagebox.askyesno("Cerrar Sesión", "¿Está seguro que desea cerrar sesión?"):
            self.current_user = None
            self.destroy()
            # Reiniciar aplicación
            from main import main
            main()
    
    def check_admin_permissions(self):
        """Verificar si el usuario tiene permisos de administrador"""
        return self.current_user and self.current_user['rol'] == 'admin'

    def configure_window(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

    def setup_ui(self):
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        self.main_area = ctk.CTkFrame(self)
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.main_area.grid_rowconfigure(0, weight=1)
        self.main_area.grid_columnconfigure(0, weight=1)

        self.setup_sidebar()
        self.setup_main_content()

    def setup_sidebar(self):
        logo_label = ctk.CTkLabel(
            self.sidebar, 
            text="Punto de Venta", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.sidebar_button_1 = ctk.CTkButton(
            self.sidebar, 
            text="📊 Dashboard", 
            command=self.show_dashboard,
            height=40
        )
        self.sidebar_button_1.grid(row=1, column=0, padx=20, pady=10)

        self.sidebar_button_2 = ctk.CTkButton(
            self.sidebar, 
            text="🛒 Ventas", 
            command=self.show_ventas,
            height=40
        )
        self.sidebar_button_2.grid(row=2, column=0, padx=20, pady=10)

        self.sidebar_button_3 = ctk.CTkButton(
            self.sidebar, 
            text="📦 Inventario", 
            command=self.show_inventario,
            height=40
        )
        self.sidebar_button_3.grid(row=3, column=0, padx=20, pady=10)

        self.sidebar_button_4 = ctk.CTkButton(
            self.sidebar, 
            text="📈 Reportes", 
            command=self.show_reportes,
            height=40
        )
        self.sidebar_button_4.grid(row=4, column=0, padx=20, pady=10)

        ctk.CTkFrame(self.sidebar, height=2).grid(row=5, column=0, padx=20, pady=20, sticky="ew")

        self.sidebar_button_5 = ctk.CTkButton(
            self.sidebar, 
            text="⚙️ Configuración", 
            command=self.show_configuracion,
            height=40
        )
        self.sidebar_button_5.grid(row=6, column=0, padx=20, pady=10)
        
        self.sidebar_button_6 = ctk.CTkButton(
            self.sidebar, 
            text="🧾 Facturas", 
            command=self.show_facturas,
            height=40
        )
        self.sidebar_button_6.grid(row=7, column=0, padx=20, pady=10)
        
        # Botón de códigos de barras con atajo
        self.sidebar_button_barcode = ctk.CTkButton(
            self.sidebar, 
            text="📷 Códigos",
            command=self.open_barcode_scanner,
            height=40,
            fg_color="#2196F3",
            hover_color="#1976D2"
        )
        self.sidebar_button_barcode.grid(row=7, column=0, padx=20, pady=10)
        
        # Info de usuario y atajos
        shortcuts_frame = ctk.CTkFrame(self.sidebar)
        shortcuts_frame.grid(row=9, column=0, padx=20, pady=(10, 5), sticky="ew")
        
        self.user_label = ctk.CTkLabel(
            shortcuts_frame,
            text="👤 Usuario",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        self.user_label.pack(pady=5)
        
        # Atajos de teclado
        shortcuts_text = ctk.CTkLabel(
            shortcuts_frame,
            text="Atajos:\nF12 - Escanear\nF5 - Dashboard",
            font=ctk.CTkFont(size=10),
            text_color="gray",
            justify="left"
        )
        shortcuts_text.pack(pady=5)
        
        # Botón cerrar sesión
        self.logout_button = ctk.CTkButton(
            self.sidebar,
            text="🚪 Cerrar Sesión",
            command=self.logout,
            height=35,
            fg_color="gray",
            hover_color="darkgray"
        )
        self.logout_button.grid(row=8, column=0, padx=20, pady=(5, 20))

    def setup_main_content(self):
        self.current_frame = None
        self.show_dashboard()

    def clear_main_area(self):
        if self.current_frame:
            self.current_frame.destroy()

    def show_dashboard(self):
        self.clear_main_area()
        self.current_frame = DashboardFrame(self.main_area, self.reportes_manager)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_ventas(self):
        self.clear_main_area()
        self.current_frame = VentasFrame(self.main_area, self.ventas_manager, self.inventario_manager, self.current_user)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_inventario(self):
        self.clear_main_area()
        try:
            # Intentar usar el inventario con soporte de códigos de barras
            self.current_frame = InventarioBarcodeFrame(
                self.main_area, 
                self.inventario_manager,
                self.barcode_service
            )
        except Exception as e:
            # Fallback al inventario normal si hay errores
            print(f"Error cargando inventario con códigos: {e}")
            self.current_frame = InventarioFrame(self.main_area, self.inventario_manager)
        
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_reportes(self):
        self.clear_main_area()
        self.current_frame = ReportesFrame(self.main_area, self.reportes_manager)
        self.current_frame.grid(row=0, column=0, sticky="nsew")

    def show_configuracion(self):
        self.clear_main_area()
        self.current_frame = ConfiguracionFrame(self.main_area)
        self.current_frame.grid(row=0, column=0, sticky="nsew")
    
    def show_facturas(self):
        """Mostrar ventana de facturación"""
        try:
            invoice_dialog = InvoiceDialog(self)
            self.wait_window(invoice_dialog)
        except Exception as e:
            messagebox.showerror("Error", f"Error abriendo módulo de facturas: {str(e)}")
    
    def setup_keyboard_shortcuts(self):
        """Configurar atajos de teclado"""
        self.bind('<F12>', lambda e: self.open_barcode_scanner())
        self.bind('<F5>', lambda e: self.show_dashboard())
        self.bind('<Control-s>', lambda e: self.show_reportes())
        self.bind('<Control-i>', lambda e: self.show_inventario())
        self.bind('<Control-v>', lambda e: self.show_ventas())
        self.bind('<Escape>', self.close_dialog_on_escape)
        
        # Atajos adicionales con Shift
        self.bind('<Shift-F12>', lambda e: self.open_barcode_manual())
        self.bind('<Control-b>', lambda e: self.show_barcode_settings())
    
    def close_dialog_on_escape(self, event):
        """Cerrar cualquier diálogo abierto con Escape"""
        try:
            focused_widget = self.focus_get()
            if isinstance(focused_widget, ctk.CTkToplevel):
                focused_widget.destroy()
        except:
            pass
    
    def open_barcode_scanner(self):
        """Abrir diálogo de escaneo de códigos de barras"""
        try:
            # Asegurar que la ventana principal esté completamente inicializada
            self.update_idletasks()
            
            # Callback para cuando se escanea un producto
            def on_product_scanned(producto):
                # Actualizar o agregar al carrito si estamos en ventas
                if hasattr(self, 'current_frame') and hasattr(self.current_frame, 'carrito'):
                    self.add_producto_desde_barcode(producto)
                # O si estamos en inventario, mostrar detalles
                elif hasattr(self, 'current_frame') and hasattr(self.current_frame, 'producto_seleccionado'):
                    self.current_frame.mostrar_producto_formulario(producto)
                # Sino, mostrar información del producto
                else:
                    self.mostrar_info_producto(producto)
            
            # Abrir diálogo de escaneo
            barcode_dialog = BarcodeScanDialog(self, on_product_scanned)
            
            # Esperar a que el diálogo se cierre
            self.wait_window(barcode_dialog)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error abriendo escáner de códigos: {str(e)}")
    
    def open_barcode_manual(self):
        """Abrir entrada manual de código de barras"""
        try:
            from tkinter import simpledialog
            
            barcode = simpledialog.askstring(
                "Entrada Manual",
                "Ingrese el código de barras manualmente:",
                parent=self
            )
            
            if barcode:
                producto = self.barcode_service.scan_product_by_barcode(barcode.strip())
                if producto:
                    self.mostrar_info_producto(producto)
                else:
                    messagebox.showinfo("No Encontrado", f"No se encontró producto con código: {barcode}")
        
        except Exception as e:
            messagebox.showerror("Error", f"Error en entrada manual: {str(e)}")
    
    def mostrar_info_producto(self, producto):
        """Mostrar información de producto escaneado"""
        try:
            info_text = f"""📦 Producto Escaneado
            
Nombre: {producto['nombre']}
Precio: ${producto['precio']:.2f}
Stock: {producto['stock']}
Código: {producto.get('codigo_barras', 'N/A')}
Categoría: {producto.get('categoria', 'Sin categoría')}
Descripción: {producto.get('descripcion', 'Sin descripción')}
"""
            
            messagebox.showinfo("Información del Producto", info_text)
        
        except Exception as e:
            messagebox.showerror("Error", f"Error mostrando información: {str(e)}")
    
    def add_producto_desde_barcode(self, producto):
        """Agregar producto al carrito desde código de barras"""
        try:
            # Verificar si estamos en el frame de ventas
            if not hasattr(self, 'current_frame') or not self.current_frame:
                return
            
            # Verificar stock disponible
            if producto['stock'] <= 0:
                messagebox.showwarning("Sin Stock", f"El producto '{producto['nombre']}' no tiene stock disponible")
                return
            
            # Si el frame actual tiene soporte de carrito (VentasFrame)
            if hasattr(self.current_frame, 'carrito') and callable(getattr(self.current_frame, 'actualizar_carrito_display')):
                # Buscar si ya está en el carrito
                for i, (item_producto, cantidad, descuento) in enumerate(self.current_frame.carrito):
                    if item_producto and item_producto.id == producto.get('id'):
                        if cantidad < producto['stock']:
                            self.current_frame.carrito[i] = (item_producto, cantidad + 1, descuento)
                            self.current_frame.actualizar_carrito_display()
                            messagebox.showinfo("Agregado", f"Se agregó una unidad de '{producto['nombre']}'")
                        else:
                            messagebox.showwarning("Stock Límite", f"No hay más stock disponible de '{producto['nombre']}'")
                        return
            
                # Si no está, agregarlo al carrito
                self.current_frame.carrito.append((producto, 1, 0.0))
                self.current_frame.actualizar_carrito_display()
            
                # Mostrar notificación
                messagebox.showinfo("Agregado", f"'{producto['nombre']}' agregado al carrito\nStock restante: {producto['stock'] - 1}")
            else:
                # Mostrar mensaje informativo si no hay soporte de carrito
                messagebox.showinfo(
                    "Producto Escaneado", 
                    f"Producto: {producto['nombre']}\nPrecio: ${producto['precio']:.2f}\nStock: {producto['stock']}\nCódigo: {producto.get('codigo_barras', 'N/A')}"
                )
        
        except Exception as e:
            messagebox.showerror("Error", f"Error procesando producto escaneado: {str(e)}")
    
    def show_barcode_settings(self):
        """Mostrar configuración del lector de códigos"""
        try:
            # Obtener estadísticas
            stats = self.barcode_service.get_barcode_statistics()
            
            settings_text = f"""⚙️ Configuración del Lector de Códigos
            
📊 Estadísticas:
- Búsquedas exitosas: {stats.get('successful_lookups', 0)}
- Búsquedas fallidas: {stats.get('failed_lookups', 0)}
- Tasa de éxito: {stats.get('success_rate', 0):.1%}
- Productos con códigos: {stats.get('products_with_barcodes', 0)}
- Cobertura: {stats.get('barcode_coverage', 0):.1%}
- Productos totales: {stats.get('total_products', 0)}

📱 Hardware:
- Cámara: {'Conectada' if self.barcode_service.barcode_service._camera and self.barcode_service.barcode_service._camera.isOpened() else 'No detectada'}
- Escaneo activo: {'Sí' if self.barcode_service.barcode_service._running else 'No'}

💡 Atajos:
- F12: Abrir escáner
- Shift+F12: Entrada manual
- Ctrl+B: Esta configuración"""
            
            messagebox.showinfo("Configuración de Códigos", settings_text)
        
        except Exception as e:
            messagebox.showerror("Error", f"Error obteniendo configuración: {str(e)}")
    


    def actualizar_metricas_inicial(self):
        thread = threading.Thread(target=self.cargar_datos_iniciales)
        thread.daemon = True
        thread.start()

    def cargar_datos_iniciales(self):
        try:
            productos, _ = self.inventario_manager.buscar_productos()
            if not productos:
                self.crear_datos_prueba()
        except Exception as e:
            print(f"Error al cargar datos iniciales: {e}")

    def crear_datos_prueba(self):
        productos_prueba = [
            ("Laptop HP", 15000.00, 10, "001", "Laptop HP 15 pulgadas", "Electrónica"),
            ("Mouse USB", 150.00, 50, "002", "Mouse inalámbrico USB", "Accesorios"),
            ("Teclado Mecánico", 800.00, 25, "003", "Teclado mecánico RGB", "Accesorios"),
            ("Monitor 24\"", 3500.00, 15, "004", "Monitor LED 24 pulgadas", "Electrónica"),
            ("Impresora Laser", 4500.00, 8, "005", "Impresora láser blanco y negro", "Oficina"),
            ("USB 32GB", 120.00, 100, "006", "Memoria USB 32GB", "Accesorios"),
            ("Webcam HD", 450.00, 30, "007", "Webcam 720p HD", "Accesorios"),
            ("Audífonos Bluetooth", 650.00, 40, "008", "Audífonos inalámbricos Bluetooth", "Accesorios"),
            ("Disco Duro 1TB", 1200.00, 20, "009", "Disco duro externo 1TB", "Almacenamiento"),
            ("Tablet 10\"", 5500.00, 12, "010", "Tablet Android 10 pulgadas", "Electrónica")
        ]
        
        for nombre, precio, stock, codigo, desc, categoria in productos_prueba:
            self.inventario_manager.agregar_producto(nombre, precio, stock, codigo, desc, categoria)


class DashboardFrame(ctk.CTkFrame):
    def __init__(self, parent, reportes_manager: ReportesManager):
        super().__init__(parent)
        self.reportes_manager = reportes_manager
        self.setup_ui()
        self.actualizar_datos()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

        title_label = ctk.CTkLabel(
            self, 
            text="Dashboard Principal", 
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10))

        self.setup_metricas_cards()
        self.setup_graficos_frame()

    def setup_metricas_cards(self):
        cards_frame = ctk.CTkFrame(self)
        cards_frame.grid(row=1, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        cards_frame.grid_columnconfigure(0, weight=1)
        cards_frame.grid_columnconfigure(1, weight=1)
        cards_frame.grid_columnconfigure(2, weight=1)
        cards_frame.grid_columnconfigure(3, weight=1)

        self.card_ventas_hoy = self.crear_metrica_card(cards_frame, 0, "Ventas Hoy", "🛒", "#4CAF50")
        self.card_ingresos_hoy = self.crear_metrica_card(cards_frame, 1, "Ingresos Hoy", "💰", "#2196F3")
        self.card_productos = self.crear_metrica_card(cards_frame, 2, "Total Productos", "📦", "#FF9800")
        self.card_stock_bajo = self.crear_metrica_card(cards_frame, 3, "Stock Bajo", "⚠️", "#F44336")

    def crear_metrica_card(self, parent, column, title, icon, color):
        card = ctk.CTkFrame(parent)
        card.grid(row=0, column=column, padx=5, pady=5, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        icon_label = ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=30))
        icon_label.grid(row=0, column=0, padx=10, pady=(10, 5))

        title_label = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=14))
        title_label.grid(row=1, column=0, padx=10, pady=(0, 5))

        value_label = ctk.CTkLabel(card, text="0", font=ctk.CTkFont(size=20, weight="bold"))
        value_label.grid(row=2, column=0, padx=10, pady=(0, 10))

        return value_label

    def setup_graficos_frame(self):
        self.graficos_frame = ctk.CTkFrame(self)
        self.graficos_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        self.graficos_frame.grid_columnconfigure(0, weight=1)
        self.graficos_frame.grid_columnconfigure(1, weight=1)
        self.graficos_frame.grid_rowconfigure(0, weight=1)

        self.setup_resumen_ventas()
        self.setup_productos_destacados()

    def setup_resumen_ventas(self):
        ventas_frame = ctk.CTkFrame(self.graficos_frame)
        ventas_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        ventas_frame.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(ventas_frame, text="Resumen de Ventas", font=ctk.CTkFont(size=18, weight="bold"))
        title.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.ventas_text = ctk.CTkTextbox(ventas_frame, height=200)
        self.ventas_text.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nsew")

    def setup_productos_destacados(self):
        productos_frame = ctk.CTkFrame(self.graficos_frame)
        productos_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        productos_frame.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(productos_frame, text="Productos Más Vendidos", font=ctk.CTkFont(size=18, weight="bold"))
        title.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.productos_text = ctk.CTkTextbox(productos_frame, height=200)
        self.productos_text.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nsew")

    def actualizar_datos(self):
        try:
            metricas = self.reportes_manager.obtener_metricas_tiempo_real()
            productos_vendidos = self.reportes_manager.ventas_manager.obtener_productos_mas_vendidos(5)

            self.card_ventas_hoy.configure(text=str(metricas['resumen_diario']['ventas']))
            self.card_ingresos_hoy.configure(text=f"C${metricas['resumen_diario']['ingresos']:,.2f}")
            self.card_productos.configure(text=str(metricas['inventario']['total_productos']))
            self.card_stock_bajo.configure(text=str(metricas['inventario']['productos_bajo_stock']))

            ventas_info = f"""Ventas Hoy: {metricas['resumen_diario']['ventas']}
Ingresos: C${metricas['resumen_diario']['ingresos']:,.2f}
Productos Vendidos: {metricas['resumen_diario']['productos_vendidos']}

Resumen Semanal:
Ventas: {metricas['resumen_semanal']['ventas']}
Ingresos: C${metricas['resumen_semanal']['ingresos']:,.2f}

Resumen Mensual:
Ventas: {metricas['resumen_mensual']['ventas']}
Ingresos: C${metricas['resumen_mensual']['ingresos']:,.2f}"""

            self.ventas_text.delete("1.0", "end")
            self.ventas_text.insert("1.0", ventas_info)

            productos_info = ""
            for i, producto in enumerate(productos_vendidos, 1):
                nombre = producto['nombre']
                cantidad = producto['cantidad_vendida']
                total = producto['ingresos_totales']
                
                productos_info += f"{i}. {nombre}\n"
                productos_info += f"   Unidades: {cantidad}\n"
                productos_info += f"   Total: C${total:,.2f}\n\n"

            self.productos_text.delete("1.0", "end")
            if productos_info:
                self.productos_text.insert("1.0", productos_info)
            else:
                self.productos_text.insert("1.0", "No hay ventas registradas")

        except Exception as e:
            print(f"Error al actualizar dashboard: {e}")


class VentasFrame(ctk.CTkFrame):
    def __init__(self, parent, ventas_manager: VentasManager, inventario_manager: InventarioManager, current_user=None):
        super().__init__(parent)
        self.ventas_manager = ventas_manager
        self.inventario_manager = inventario_manager
        self.current_user = current_user
        self.carrito = []
        self.setup_ui()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        title = ctk.CTkLabel(self, text="Punto de Venta", font=ctk.CTkFont(size=24, weight="bold"))
        title.grid(row=0, column=0, columnspan=3, padx=20, pady=(20, 10))

        self.setup_productos_selector()
        self.setup_carrito()
        self.setup_resumen_venta()

    def setup_productos_selector(self):
        productos_frame = ctk.CTkFrame(self)
        productos_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        productos_frame.grid_columnconfigure(0, weight=1)
        productos_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(productos_frame, text="Productos", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=10, pady=10)

        self.productos_listbox = tk.Listbox(productos_frame, height=25)
        self.productos_listbox.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.productos_listbox.bind('<Double-1>', self.agregar_al_carrito)

        scrollbar = ttk.Scrollbar(productos_frame, orient="vertical", command=self.productos_listbox.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.productos_listbox.configure(yscrollcommand=scrollbar.set)

        self.search_producto_entry = ctk.CTkEntry(productos_frame, placeholder_text="Buscar producto...")
        self.search_producto_entry.grid(row=2, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="ew")
        self.search_producto_entry.bind("<KeyRelease>", self.buscar_productos_venta)

        self.cargar_productos_venta()

    def setup_carrito(self):
        carrito_frame = ctk.CTkFrame(self)
        carrito_frame.grid(row=1, column=1, padx=20, pady=10, sticky="nsew")
        carrito_frame.grid_columnconfigure(0, weight=1)
        carrito_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(carrito_frame, text="Carrito de Compras", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=10, pady=10)

        self.carrito_tree = ttk.Treeview(carrito_frame, columns=("producto", "cantidad", "precio", "subtotal"), show="headings")
        self.carrito_tree.heading("producto", text="Producto")
        self.carrito_tree.heading("cantidad", text="Cantidad")
        self.carrito_tree.heading("precio", text="Precio")
        self.carrito_tree.heading("subtotal", text="Subtotal")
        
        self.carrito_tree.column("producto", width=200)
        self.carrito_tree.column("cantidad", width=80)
        self.carrito_tree.column("precio", width=80)
        self.carrito_tree.column("subtotal", width=80)

        self.carrito_tree.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")

        carrito_buttons = ctk.CTkFrame(carrito_frame)
        carrito_buttons.grid(row=2, column=0, padx=10, pady=(0, 10))

        ctk.CTkButton(carrito_buttons, text="➖", command=self.reducir_cantidad, width=40).grid(row=0, column=0, padx=2)
        ctk.CTkButton(carrito_buttons, text="➕", command=self.aumentar_cantidad, width=40).grid(row=0, column=1, padx=2)
        ctk.CTkButton(carrito_buttons, text="🗑️", command=self.eliminar_del_carrito, width=40).grid(row=0, column=2, padx=2)

    def setup_resumen_venta(self):
        resumen_frame = ctk.CTkFrame(self)
        resumen_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        resumen_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(resumen_frame, text="Resumen de Venta", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=10, pady=10)

        self.subtotal_label = ctk.CTkLabel(resumen_frame, text="Subtotal: C$0.00", font=ctk.CTkFont(size=14))
        self.subtotal_label.grid(row=1, column=0, padx=10, pady=5, sticky="w")

        self.iva_label = ctk.CTkLabel(resumen_frame, text="IVA (16%): C$0.00", font=ctk.CTkFont(size=14))
        self.iva_label.grid(row=2, column=0, padx=10, pady=5, sticky="w")

        self.total_label = ctk.CTkLabel(resumen_frame, text="Total: C$0.00", font=ctk.CTkFont(size=16, weight="bold"))
        self.total_label.grid(row=3, column=0, padx=10, pady=5, sticky="w")

        buttons_frame = ctk.CTkFrame(resumen_frame)
        buttons_frame.grid(row=1, column=1, rowspan=3, padx=10, pady=5)

        self.pagar_btn = ctk.CTkButton(buttons_frame, text="💳 Pagar", command=self.procesar_pago, height=40, width=120)
        self.pagar_btn.grid(row=0, column=0, padx=5)

        self.cancelar_btn = ctk.CTkButton(buttons_frame, text="❌ Cancelar", command=self.cancelar_venta, height=40, width=120)
        self.cancelar_btn.grid(row=0, column=1, padx=5)

    def cargar_productos_venta(self):
        self.productos_listbox.delete(0, tk.END)
        productos, _ = self.inventario_manager.buscar_productos()
        
        for producto in productos:
            if producto.stock > 0:
                display_text = f"{producto.nombre} - C${producto.precio:,.2f} (Stock: {producto.stock})"
                self.productos_listbox.insert(tk.END, display_text)

    def buscar_productos_venta(self, event=None):
        termino = self.search_producto_entry.get().lower()
        self.productos_listbox.delete(0, tk.END)
        
        productos, _ = self.inventario_manager.buscar_productos(termino)
        
        for producto in productos:
            if producto.stock > 0:
                display_text = f"{producto.nombre} - C${producto.precio:,.2f} (Stock: {producto.stock})"
                self.productos_listbox.insert(tk.END, display_text)

    def agregar_al_carrito(self, event):
        print("DEBUG: agregar_al_carrito llamado")
        seleccion = self.productos_listbox.curselection()
        print(f"DEBUG: selección: {seleccion}")
        
        if seleccion:
            index = seleccion[0]
            display_text = self.productos_listbox.get(index)
            print(f"DEBUG: texto seleccionado: {display_text}")
            producto_nombre = display_text.split(" - ")[0]
            productos, _ = self.inventario_manager.buscar_productos(producto_nombre)
            
            if productos:
                producto = productos[0]
                print(f"DEBUG: producto encontrado: {producto.nombre}")
                if producto and producto.stock > 0:
                    for i, item in enumerate(self.carrito):
                        if item[0].id == producto.id:
                            if item[1] < producto.stock:
                                self.carrito[i] = (item[0], item[1] + 1, item[2])
                            break
                    else:
                        self.carrito.append((producto, 1, 0.0))
                        print(f"DEBUG: producto agregado al carrito: {producto.nombre}")
                    
                    self.actualizar_carrito_display()
            else:
                print("DEBUG: No se encontraron productos")
        else:
            print("DEBUG: No hay selección")

    def actualizar_carrito_display(self):
        for item in self.carrito_tree.get_children():
            self.carrito_tree.delete(item)
        
        subtotal = 0
        for producto, cantidad, descuento in self.carrito:
            # Convert Decimal to float to avoid type errors
            item_subtotal = float(producto.precio) * cantidad * (1 - descuento/100)
            self.carrito_tree.insert("", "end", values=(
                producto.nombre,
                cantidad,
                f"C${float(producto.precio):,.2f}",
                f"C${item_subtotal:,.2f}"
            ))
            subtotal += item_subtotal
        
        iva = subtotal * 0.16
        total = subtotal + iva
        
        self.subtotal_label.configure(text=f"Subtotal: C${subtotal:,.2f}")
        self.iva_label.configure(text=f"IVA (16%): C${iva:,.2f}")
        self.total_label.configure(text=f"Total: C${total:,.2f}")

    def aumentar_cantidad(self):
        seleccion = self.carrito_tree.selection()
        if seleccion:
            index = self.carrito_tree.index(seleccion[0])
            if index < len(self.carrito):
                producto, cantidad, descuento = self.carrito[index]
                if cantidad < producto.stock:
                    self.carrito[index] = (producto, cantidad + 1, descuento)
                    self.actualizar_carrito_display()

    def reducir_cantidad(self):
        seleccion = self.carrito_tree.selection()
        if seleccion:
            index = self.carrito_tree.index(seleccion[0])
            if index < len(self.carrito):
                producto, cantidad, descuento = self.carrito[index]
                if cantidad > 1:
                    self.carrito[index] = (producto, cantidad - 1, descuento)
                else:
                    del self.carrito[index]
                self.actualizar_carrito_display()

    def eliminar_del_carrito(self):
        seleccion = self.carrito_tree.selection()
        if seleccion:
            index = self.carrito_tree.index(seleccion[0])
            if index < len(self.carrito):
                del self.carrito[index]
                self.actualizar_carrito_display()

    def procesar_pago(self):
        if not self.carrito:
            messagebox.showwarning("Advertencia", "El carrito está vacío")
            return

        try:
            # Convertir el carrito de tuplas a diccionarios para el API
            carrito_dict = []
            for producto, cantidad, descuento in self.carrito:
                carrito_dict.append({
                    'producto_id': producto.id,
                    'cantidad': cantidad,
                    'descuento': descuento
                })
            
            venta = self.ventas_manager.crear_venta(carrito_dict, self.current_user['id'] if self.current_user else None)
            if venta:
                messagebox.showinfo("Éxito", f"Venta procesada correctamente\nTotal: C${venta.total:,.2f}")
            self.carrito = []
            self.actualizar_carrito_display()
            self.cargar_productos_venta()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"Error procesando venta: {str(e)}")

    def cancelar_venta(self):
        if messagebox.askyesno("Confirmar", "¿Está seguro de cancelar la venta?"):
            self.carrito = []
            self.actualizar_carrito_display()


class InventarioFrame(ctk.CTkFrame):
    def __init__(self, parent, inventario_manager: InventarioManager):
        super().__init__(parent)
        self.inventario_manager = inventario_manager
        self.producto_seleccionado = None
        self.setup_ui()
        self.cargar_productos()

    def setup_ui(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(self, text="Gestión de Inventario", font=ctk.CTkFont(size=24, weight="bold"))
        title.grid(row=0, column=0, columnspan=3, padx=20, pady=(20, 10))

        self.setup_toolbar()
        self.setup_productos_lista()
        self.setup_formulario()

    def setup_toolbar(self):
        toolbar = ctk.CTkFrame(self)
        toolbar.grid(row=1, column=0, columnspan=3, padx=20, pady=10, sticky="ew")

        self.search_entry = ctk.CTkEntry(toolbar, placeholder_text="Buscar producto...", width=300)
        self.search_entry.grid(row=0, column=0, padx=10, pady=10)
        self.search_entry.bind("<KeyRelease>", self.buscar_productos)

        self.categoria_combo = ctk.CTkComboBox(toolbar, values=["Todas"] + self.inventario_manager.obtener_categorias())
        self.categoria_combo.grid(row=0, column=1, padx=10, pady=10)
        self.categoria_combo.set("Todas")
        self.categoria_combo.bind("<<ComboboxSelected>>", self.buscar_productos)

        add_btn = ctk.CTkButton(toolbar, text="➕ Nuevo Producto", command=self.nuevo_producto)
        add_btn.grid(row=0, column=2, padx=10, pady=10)

        delete_btn = ctk.CTkButton(toolbar, text="🗑️ Eliminar", command=self.eliminar_producto)
        delete_btn.grid(row=0, column=3, padx=10, pady=10)

    def setup_productos_lista(self):
        lista_frame = ctk.CTkFrame(self)
        lista_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        lista_frame.grid_columnconfigure(0, weight=1)
        lista_frame.grid_rowconfigure(0, weight=1)

        self.productos_tree = ttk.Treeview(lista_frame, columns=("nombre", "precio", "stock", "categoria"), show="headings")
        self.productos_tree.heading("nombre", text="Producto")
        self.productos_tree.heading("precio", text="Precio")
        self.productos_tree.heading("stock", text="Stock")
        self.productos_tree.heading("categoria", text="Categoría")
        
        self.productos_tree.column("nombre", width=300)
        self.productos_tree.column("precio", width=100)
        self.productos_tree.column("stock", width=80)
        self.productos_tree.column("categoria", width=150)

        self.productos_tree.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.productos_tree.bind("<<TreeviewSelect>>", self.seleccionar_producto)

        scrollbar = ttk.Scrollbar(lista_frame, orient="vertical", command=self.productos_tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.productos_tree.configure(yscrollcommand=scrollbar.set)

    def setup_formulario(self):
        form_frame = ctk.CTkFrame(self)
        form_frame.grid(row=2, column=2, padx=20, pady=10, sticky="nsew")
        form_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form_frame, text="Detalles del Producto", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, columnspan=2, padx=10, pady=10)

        ctk.CTkLabel(form_frame, text="Nombre:").grid(row=1, column=0, padx=10, pady=5, sticky="w")
        self.nombre_entry = ctk.CTkEntry(form_frame, width=200)
        self.nombre_entry.grid(row=1, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(form_frame, text="Precio:").grid(row=2, column=0, padx=10, pady=5, sticky="w")
        self.precio_entry = ctk.CTkEntry(form_frame, width=200)
        self.precio_entry.grid(row=2, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(form_frame, text="Stock:").grid(row=3, column=0, padx=10, pady=5, sticky="w")
        self.stock_entry = ctk.CTkEntry(form_frame, width=200)
        self.stock_entry.grid(row=3, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(form_frame, text="Código de Barras:").grid(row=4, column=0, padx=10, pady=5, sticky="w")
        self.codigo_entry = ctk.CTkEntry(form_frame, width=200)
        self.codigo_entry.grid(row=4, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(form_frame, text="Categoría:").grid(row=5, column=0, padx=10, pady=5, sticky="w")
        self.categoria_entry = ctk.CTkEntry(form_frame, width=200)
        self.categoria_entry.grid(row=5, column=1, padx=10, pady=5, sticky="ew")

        ctk.CTkLabel(form_frame, text="Descripción:").grid(row=6, column=0, padx=10, pady=5, sticky="nw")
        self.descripcion_text = ctk.CTkTextbox(form_frame, width=200, height=60)
        self.descripcion_text.grid(row=6, column=1, padx=10, pady=5, sticky="ew")

        button_frame = ctk.CTkFrame(form_frame)
        button_frame.grid(row=7, column=0, columnspan=2, padx=10, pady=10)

        save_btn = ctk.CTkButton(button_frame, text="💾 Guardar", command=self.guardar_producto)
        save_btn.grid(row=0, column=0, padx=5)

        cancel_btn = ctk.CTkButton(button_frame, text="❌ Cancelar", command=self.limpiar_formulario)
        cancel_btn.grid(row=0, column=1, padx=5)

    def cargar_productos(self):
        for item in self.productos_tree.get_children():
            self.productos_tree.delete(item)
        
        productos, _ = self.inventario_manager.buscar_productos()
        for producto in productos:
            self.productos_tree.insert("", "end", values=(
                producto.nombre,
                f"${producto.precio:.2f}",
                producto.stock,
                producto.categoria or "Sin categoría"
            ))

    def buscar_productos(self, event=None):
        termino = self.search_entry.get()
        categoria = self.categoria_combo.get()
        
        if categoria == "Todas":
            categoria = ""
        
        productos = self.inventario_manager.buscar_productos(termino, categoria)
        
        for item in self.productos_tree.get_children():
            self.productos_tree.delete(item)
        
        for producto in productos:
            self.productos_tree.insert("", "end", values=(
                producto.nombre,
                f"${producto.precio:.2f}",
                producto.stock,
                producto.categoria or "Sin categoría"
            ))

    def seleccionar_producto(self, event):
        seleccion = self.productos_tree.selection()
        if seleccion:
            item = self.productos_tree.item(seleccion[0])
            values = item['values']
            
            producto_nombre = values[0]
            productos = self.inventario_manager.buscar_productos(producto_nombre)
            if productos:
                producto = productos[0]
                self.producto_seleccionado = producto
                self.mostrar_producto_formulario(producto)

    def mostrar_producto_formulario(self, producto):
        self.nombre_entry.delete(0, "end")
        self.nombre_entry.insert(0, producto.nombre)
        
        self.precio_entry.delete(0, "end")
        self.precio_entry.insert(0, str(producto.precio))
        
        self.stock_entry.delete(0, "end")
        self.stock_entry.insert(0, str(producto.stock))
        
        self.codigo_entry.delete(0, "end")
        self.codigo_entry.insert(0, producto.codigo_barras)
        
        self.categoria_entry.delete(0, "end")
        self.categoria_entry.insert(0, producto.categoria)
        
        self.descripcion_text.delete("1.0", "end")
        self.descripcion_text.insert("1.0", producto.descripcion)

    def limpiar_formulario(self):
        self.nombre_entry.delete(0, "end")
        self.precio_entry.delete(0, "end")
        self.stock_entry.delete(0, "end")
        self.codigo_entry.delete(0, "end")
        self.categoria_entry.delete(0, "end")
        self.descripcion_text.delete("1.0", "end")
        self.producto_seleccionado = None

    def nuevo_producto(self):
        self.limpiar_formulario()
        self.nombre_entry.focus()

    def guardar_producto(self):
        try:
            nombre = self.nombre_entry.get().strip()
            precio = float(self.precio_entry.get())
            stock = int(self.stock_entry.get())
            codigo_barras = self.codigo_entry.get().strip()
            categoria = self.categoria_entry.get().strip()
            descripcion = self.descripcion_text.get("1.0", "end-1c").strip()

            if not nombre:
                messagebox.showerror("Error", "El nombre del producto es obligatorio")
                return

            if self.producto_seleccionado:
                self.inventario_manager.actualizar_producto(
                    self.producto_seleccionado.id,
                    nombre=nombre,
                    precio=precio,
                    stock=stock,
                    codigo_barras=codigo_barras,
                    categoria=categoria,
                    descripcion=descripcion
                )
                messagebox.showinfo("Éxito", "Producto actualizado correctamente")
            else:
                self.inventario_manager.agregar_producto(
                    nombre, precio, stock, codigo_barras, descripcion, categoria
                )
                messagebox.showinfo("Éxito", "Producto agregado correctamente")

            self.limpiar_formulario()
            self.cargar_productos()
            self.actualizar_categorias()

        except ValueError as e:
            messagebox.showerror("Error", "Por favor ingrese valores válidos")
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar producto: {e}")

    def eliminar_producto(self):
        if not self.producto_seleccionado:
            messagebox.showwarning("Advertencia", "Seleccione un producto para eliminar")
            return

        if messagebox.askyesno("Confirmar", f"¿Está seguro de eliminar {self.producto_seleccionado.nombre}?"):
            if self.inventario_manager.eliminar_producto(self.producto_seleccionado.id):
                messagebox.showinfo("Éxito", "Producto eliminado correctamente")
                self.limpiar_formulario()
                self.cargar_productos()
                self.actualizar_categorias()
            else:
                messagebox.showerror("Error", "No se pudo eliminar el producto")

    def actualizar_categorias(self):
        categorias = ["Todas"] + self.inventario_manager.obtener_categorias()
        self.categoria_combo.configure(values=categorias)


class ReportesFrame(ctk.CTkFrame):
    def __init__(self, parent, reportes_manager: ReportesManager):
        super().__init__(parent)
        self.reportes_manager = reportes_manager
        self.setup_ui()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(self, text="Reportes y Análisis", font=ctk.CTkFont(size=24, weight="bold"))
        title.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.setup_toolbar()
        self.setup_reporte_content()

    def setup_toolbar(self):
        toolbar = ctk.CTkFrame(self)
        toolbar.grid(row=1, column=0, padx=20, pady=10, sticky="ew")

        ctk.CTkButton(toolbar, text="📊 Reporte General", command=self.mostrar_reporte_general).grid(row=0, column=0, padx=5, pady=5)
        ctk.CTkButton(toolbar, text="💰 Reporte Financiero", command=self.mostrar_reporte_financiero).grid(row=0, column=1, padx=5, pady=5)
        ctk.CTkButton(toolbar, text="📦 Reporte Productos", command=self.mostrar_reporte_productos).grid(row=0, column=2, padx=5, pady=5)
        ctk.CTkButton(toolbar, text="📅 Reporte Personalizado", command=self.mostrar_reporte_personalizado).grid(row=0, column=3, padx=5, pady=5)

    def setup_reporte_content(self):
        self.content_frame = ctk.CTkFrame(self)
        self.content_frame.grid(row=2, column=0, padx=20, pady=(0, 20), sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        self.reporte_text = ctk.CTkTextbox(self.content_frame)
        self.reporte_text.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

    def mostrar_reporte_general(self):
        reporte = self.reportes_manager.generar_reporte_completo()
        self.mostrar_reporte_texto("REPORTE GENERAL", self.formatear_reporte_general(reporte))

    def mostrar_reporte_financiero(self):
        reporte = self.reportes_manager.generar_reporte_financiero()
        self.mostrar_reporte_texto("REPORTE FINANCIERO", self.formatear_reporte_financiero(reporte))

    def mostrar_reporte_productos(self):
        reporte = self.reportes_manager.generar_reporte_productos()
        self.mostrar_reporte_texto("REPORTE DE PRODUCTOS", self.formatear_reporte_productos(reporte))

    def mostrar_reporte_personalizado(self):
        dialog = ReportePersonalizadoDialog(self, self.reportes_manager)
        self.wait_window(dialog)

    def mostrar_reporte_texto(self, titulo, contenido):
        self.reporte_text.delete("1.0", "end")
        texto_completo = f"{titulo}\n{'='*50}\n\n{contenido}"
        self.reporte_text.insert("1.0", texto_completo)

    def formatear_reporte_general(self, reporte):
        texto = f"Fecha de generación: {reporte['fecha_generacion']}\n"
        texto += f"Período: {reporte['periodo']['inicio']} a {reporte['periodo']['fin']}\n\n"
        
        texto += "INVENTARIO\n"
        texto += f"Total productos: {reporte['inventario']['resumen']['total_productos_activos']}\n"
        texto += f"Total categorías: {reporte['inventario']['resumen']['total_categorias']}\n"
        texto += f"Valor total inventario: ${reporte['inventario']['resumen']['valor_total_inventario']:.2f}\n"
        texto += f"Productos bajo stock: {reporte['inventario']['resumen']['productos_bajo_stock']}\n\n"
        
        texto += "VENTAS\n"
        texto += f"Total ventas: {reporte['ventas']['resumen']['total_ventas']}\n"
        texto += f"Total ingresos: ${reporte['ventas']['resumen']['total_ingresos']:.2f}\n"
        texto += f"Promedio venta: ${reporte['ventas']['resumen']['promedio_venta']:.2f}\n"
        texto += f"Total IVA: ${reporte['ventas']['resumen']['total_iva']:.2f}\n\n"
        
        texto += "MÉTRICAS CLAVE\n"
        texto += f"Promedio ventas diarias: {reporte['metricas_clave']['promedio_ventas_diarias']:.1f}\n"
        texto += f"Promedio ingresos diarios: ${reporte['metricas_clave']['promedio_ingresos_diarios']:.2f}\n"
        texto += f"Ticket promedio: ${reporte['metricas_clave']['ticket_promedio']:.2f}\n"
        texto += f"Productos por transacción: {reporte['metricas_clave']['productos_por_transaccion']:.1f}\n"
        
        return texto

    def formatear_reporte_financiero(self, reporte):
        texto = f"Período: {reporte['periodo']['inicio']} a {reporte['periodo']['fin']}\n\n"
        
        texto += "INGRESOS\n"
        texto += f"Total ingresos: ${reporte['ingresos']['totales']:.2f}\n"
        texto += f"Subtotal: ${reporte['ingresos']['subtotal']:.2f}\n"
        texto += f"IVA: ${reporte['ingresos']['iva']:.2f}\n"
        texto += f"Promedio diario: ${reporte['ingresos']['promedio_diario']:.2f}\n\n"
        
        texto += "TRANSACCIONES\n"
        texto += f"Cantidad: {reporte['transacciones']['cantidad']}\n"
        texto += f"Ticket promedio: ${reporte['transacciones']['ticket_promedio']:.2f}\n"
        texto += f"Subtotal promedio: ${reporte['transacciones']['subtotal_promedio']:.2f}\n\n"
        
        texto += "INVENTARIO\n"
        texto += f"Valor actual: ${reporte['valor_inventario_actual']:.2f}\n"
        texto += f"ROI: {reporte['roi']:.2%}\n"
        
        return texto

    def formatear_reporte_productos(self, reporte):
        texto = "RESUMEN\n"
        texto += f"Total productos: {reporte['resumen']['total_productos']}\n"
        texto += f"Con stock: {reporte['resumen']['con_stock']}\n"
        texto += f"Agotados: {reporte['resumen']['agotados']}\n"
        texto += f"Bajo stock: {reporte['resumen']['bajo_stock']}\n\n"
        
        texto += "PRODUCTOS MÁS VENDIDOS\n"
        for i, producto in enumerate(reporte['mas_vendidos'], 1):
            nombre = producto['nombre']
            cantidad = producto['cantidad_vendida']
            total = producto['ingresos_totales']
            texto += f"{i}. {nombre} - {cantidad} unidades - ${total:.2f}\n"
        
        texto += "\nCATEGORÍAS\n"
        for categoria, data in reporte['categorias'].items():
            texto += f"{categoria}: {data['cantidad_productos']} productos - ${data['valor_inventario']:.2f}\n"
        
        return texto


class ReportePersonalizadoDialog(ctk.CTkToplevel):
    def __init__(self, parent, reportes_manager):
        super().__init__(parent)
        self.reportes_manager = reportes_manager
        self.title("Reporte Personalizado")
        self.geometry("400x300")
        self.resizable(False, False)
        
        self.setup_ui()

    def setup_ui(self):
        frame = ctk.CTkFrame(self)
        frame.pack(padx=20, pady=20, fill="both", expand=True)
        
        ctk.CTkLabel(frame, text="Generar Reporte Personalizado", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        
        ctk.CTkLabel(frame, text="Fecha inicio:").pack(anchor="w", padx=10, pady=(10, 0))
        self.fecha_inicio = ctk.CTkEntry(frame, placeholder_text="YYYY-MM-DD")
        self.fecha_inicio.pack(padx=10, pady=(0, 10))
        
        ctk.CTkLabel(frame, text="Fecha fin:").pack(anchor="w", padx=10, pady=(10, 0))
        self.fecha_fin = ctk.CTkEntry(frame, placeholder_text="YYYY-MM-DD")
        self.fecha_fin.pack(padx=10, pady=(0, 20))
        
        button_frame = ctk.CTkFrame(frame)
        button_frame.pack(pady=10)
        
        ctk.CTkButton(button_frame, text="Generar", command=self.generar_reporte).grid(row=0, column=0, padx=5)
        ctk.CTkButton(button_frame, text="Cancelar", command=self.destroy).grid(row=0, column=1, padx=5)

    def generar_reporte(self):
        try:
            from datetime import datetime
            fecha_inicio = datetime.strptime(self.fecha_inicio.get(), "%Y-%m-%d").date()
            fecha_fin = datetime.strptime(self.fecha_fin.get(), "%Y-%m-%d").date()
            
            reporte = self.reportes_manager.generar_reporte_completo(fecha_inicio, fecha_fin)
            
            ventana_reporte = tk.Toplevel(self)
            ventana_reporte.title("Reporte Personalizado")
            ventana_reporte.geometry("800x600")
            
            texto = tk.Text(ventana_reporte, wrap=tk.WORD)
            texto.pack(padx=10, pady=10, fill="both", expand=True)
            
            texto.insert("1.0", f"REPORTE PERSONALIZADO\n{'='*50}\n\n")
            texto.insert("end", f"Período: {fecha_inicio} a {fecha_fin}\n\n")
            texto.insert("end", "Contenido del reporte generado...")
            
            self.destroy()
            
        except ValueError:
            messagebox.showerror("Error", "Formato de fecha inválido. Use YYYY-MM-DD")


class ConfiguracionFrame(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        title = ctk.CTkLabel(self, text="Configuración", font=ctk.CTkFont(size=24, weight="bold"))
        title.grid(row=0, column=0, padx=20, pady=(20, 10))

        config_frame = ctk.CTkFrame(self)
        config_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        config_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(config_frame, text="Configuración del Sistema", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, columnspan=2, padx=10, pady=10)

        ctk.CTkLabel(config_frame, text="Nombre de la Empresa:").grid(row=1, column=0, padx=10, pady=5, sticky="w")
        self.empresa_entry = ctk.CTkEntry(config_frame, width=300)
        self.empresa_entry.grid(row=1, column=1, padx=10, pady=5, sticky="ew")
        self.empresa_entry.insert(0, "Mi Tienda POS")

        ctk.CTkLabel(config_frame, text="IVA (%):").grid(row=2, column=0, padx=10, pady=5, sticky="w")
        self.iva_entry = ctk.CTkEntry(config_frame, width=300)
        self.iva_entry.grid(row=2, column=1, padx=10, pady=5, sticky="ew")
        self.iva_entry.insert(0, "16")

        ctk.CTkLabel(config_frame, text="Moneda:").grid(row=3, column=0, padx=10, pady=5, sticky="w")
        self.moneda_combo = ctk.CTkComboBox(config_frame, values=["NIO", "MXN", "USD", "EUR"])
        self.moneda_combo.grid(row=3, column=1, padx=10, pady=5, sticky="ew")
        self.moneda_combo.set("NIO")

        ctk.CTkLabel(config_frame, text="Alerta Stock Bajo:").grid(row=4, column=0, padx=10, pady=5, sticky="w")
        self.stock_entry = ctk.CTkEntry(config_frame, width=300)
        self.stock_entry.grid(row=4, column=1, padx=10, pady=5, sticky="ew")
        self.stock_entry.insert(0, "10")

        button_frame = ctk.CTkFrame(config_frame)
        button_frame.grid(row=5, column=0, columnspan=2, padx=10, pady=20)

        ctk.CTkButton(button_frame, text="💾 Guardar", command=self.guardar_configuracion).grid(row=0, column=0, padx=5)
        ctk.CTkButton(button_frame, text="🔄 Restaurar", command=self.restaurar_configuracion).grid(row=0, column=1, padx=5)

    def guardar_configuracion(self):
        messagebox.showinfo("Éxito", "Configuración guardada correctamente")

    def restaurar_configuracion(self):
        self.empresa_entry.delete(0, "end")
        self.empresa_entry.insert(0, "Mi Tienda POS")
        self.iva_entry.delete(0, "end")
        self.iva_entry.insert(0, "16")
        self.moneda_combo.set("MXN")
        self.stock_entry.delete(0, "end")
        self.stock_entry.insert(0, "10")
        messagebox.showinfo("Éxito", "Configuración restaurada")


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    app = MainWindow()
    app.mainloop()