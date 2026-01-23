"""
Componente UI para lector de código de barras
Integración con CustomTkinter para mostrar vista de cámara y controles
"""
import cv2
import numpy as np
import threading
import time
from PIL import Image, ImageTk
import customtkinter as ctk
from typing import Optional, Callable, Dict, Any
import tkinter as tk
from tkinter import messagebox

from ..services.barcode_reader import BarcodeReaderService, BarcodeScanResult
from ..services.inventario_sql import InventarioManager
from ..exceptions import POSError, ProductoNoEncontradoError
from ..logging_config import get_logger


class BarcodeScannerFrame(ctk.CTkFrame):
    """Frame principal para escaneo de códigos de barras"""
    
    def __init__(self, parent, on_barcode_scanned: Optional[Callable] = None):
        super().__init__(parent)
        
        self.parent = parent
        self.on_barcode_scanned = on_barcode_scanned
        self.logger = get_logger('barcode_scanner_ui')
        
        # Servicios
        self.barcode_service = BarcodeReaderService()
        self.inventario_service = InventarioManager()
        
        # Estado UI
        self._scanning = False
        self._camera_connected = False
        self._last_frame = None
        self._update_thread = None
        self._stop_updating = False
        
        # Configuración de cámara
        self.camera_index = 0
        self.resolution = (640, 480)
        
        # Cache de productos escaneados recientemente
        self._scanned_products = {}
        self._scan_cooldown = 2.0  # segundos
        
        # Callback para resultados
        self.barcode_service.add_callback(self._on_barcode_detected)
        
        # Crear UI
        self._create_widgets()
        
        # Inicializar cámara en segundo plano
        self.after(100, self._initialize_camera_async)
    
    def _create_widgets(self):
        """Crear widgets del frame"""
        # Configuración principal
        self.configure(fg_color="transparent")
        
        # Frame superior con controles
        control_frame = ctk.CTkFrame(self)
        control_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        # Título
        title_label = ctk.CTkLabel(
            control_frame,
            text="📷 Lector de Códigos de Barras",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title_label.pack(side="left", padx=10)
        
        # Frame de estado
        status_frame = ctk.CTkFrame(control_frame)
        status_frame.pack(side="right", padx=10)
        
        self.status_label = ctk.CTkLabel(
            status_frame,
            text="🔴 Desconectado",
            font=ctk.CTkFont(size=12),
            text_color="red"
        )
        self.status_label.pack(side="left", padx=5)
        
        # Frame principal con vista de cámara y controles
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Frame izquierdo - Vista de cámara
        camera_frame = ctk.CTkFrame(main_frame)
        camera_frame.pack(side="left", fill="both", expand=True, padx=(5, 2.5))
        
        # Label para vista de cámara
        self.camera_label = ctk.CTkLabel(
            camera_frame,
            text="📷 Inicializando cámara...",
            font=ctk.CTkFont(size=14)
        )
        self.camera_label.pack(expand=True, fill="both", padx=10, pady=10)
        
        # Frame derecho - Controles e información
        controls_frame = ctk.CTkFrame(main_frame)
        controls_frame.pack(side="right", fill="y", padx=(2.5, 5))
        
        # Botones de control
        self.start_button = ctk.CTkButton(
            controls_frame,
            text="▶️ Iniciar Escaneo",
            command=self._toggle_scanning,
            width=200,
            height=40
        )
        self.start_button.pack(pady=10)
        
        # Configuración de escáner
        config_label = ctk.CTkLabel(
            controls_frame,
            text="⚙️ Configuración",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        config_label.pack(pady=(20, 10))
        
        # Modo de escaneo
        ctk.CTkLabel(controls_frame, text="Modo de Escaneo:").pack()
        self.scan_mode_var = tk.StringVar(value="auto")
        self.scan_mode_combo = ctk.CTkComboBox(
            controls_frame,
            variable=self.scan_mode_var,
            values=["auto", "camera", "keyboard"],
            width=180,
            command=self._on_scan_mode_changed
        )
        self.scan_mode_combo.pack(pady=(5, 10))
        
        # Estado del dispositivo
        self.device_status_label = ctk.CTkLabel(
            controls_frame,
            text="🔍 Detectando dispositivos...",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.device_status_label.pack(pady=(5, 10))
        
        # Selección de cámara (solo visible en modo cámara)
        ctk.CTkLabel(controls_frame, text="Cámara:").pack()
        self.camera_var = tk.StringVar(value="0")
        self.camera_combo = ctk.CTkComboBox(
            controls_frame,
            variable=self.camera_var,
            values=["0", "1", "2"],
            width=180,
            command=self._on_camera_changed
        )
        self.camera_combo.pack(pady=(5, 10))
        
        # Resolución
        ctk.CTkLabel(controls_frame, text="Resolución:").pack()
        self.resolution_var = tk.StringVar(value="640x480")
        resolution_combo = ctk.CTkComboBox(
            controls_frame,
            variable=self.resolution_var,
            values=["320x240", "640x480", "800x600", "1024x768"],
            width=180,
            command=self._on_resolution_changed
        )
        resolution_combo.pack(pady=(5, 10))
        
        # Configuración de escaneo
        scan_config_label = ctk.CTkLabel(
            controls_frame,
            text="🔧 Escaneo",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        scan_config_label.pack(pady=(20, 10))
        
        # Cooldown
        ctk.CTkLabel(controls_frame, text="Cooldown (seg):").pack()
        self.cooldown_var = tk.StringVar(value="2.0")
        cooldown_entry = ctk.CTkEntry(
            controls_frame,
            textvariable=self.cooldown_var,
            width=180
        )
        cooldown_entry.pack(pady=(5, 10))
        
        # Aplicar configuración
        apply_button = ctk.CTkButton(
            controls_frame,
            text="✅ Aplicar Config",
            command=self._apply_config,
            width=180
        )
        apply_button.pack(pady=10)
        
        # Estadísticas
        stats_label = ctk.CTkLabel(
            controls_frame,
            text="📊 Estadísticas",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        stats_label.pack(pady=(20, 10))
        
        self.stats_text = ctk.CTkTextbox(
            controls_frame,
            width=200,
            height=100,
            font=ctk.CTkFont(size=10)
        )
        self.stats_text.pack(pady=(5, 10))
        
        # Frame de resultados recientes
        recent_label = ctk.CTkLabel(
            controls_frame,
            text="📦 Escaneos Recientes",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        recent_label.pack(pady=(20, 10))
        
        # Scrollable frame para productos recientes
        self.recent_frame = ctk.CTkScrollableFrame(
            controls_frame,
            width=200,
            height=150
        )
        self.recent_frame.pack(fill="both", expand=True, pady=(5, 10))
    
    def _initialize_camera_async(self):
        """Inicializar cámara en segundo plano"""
        def init_camera():
            try:
                success = self.barcode_service.initialize_camera()
                if success:
                    self._camera_connected = True
                    self.after(0, self._on_camera_connected)
                else:
                    self.after(0, self._on_camera_error)
            except Exception as e:
                self.logger.error(f"Error inicializando cámara: {e}")
                self.after(0, self._on_camera_error)
        
        thread = threading.Thread(target=init_camera, daemon=True)
        thread.start()
    
    def _on_camera_connected(self):
        """Manejar cámara conectada exitosamente"""
        self.status_label.configure(
            text="🟢 Conectado",
            text_color="green"
        )
        self.start_button.configure(
            text="▶️ Iniciar Escaneo",
            state="normal"
        )
        self._start_camera_display()
    
    def _on_camera_error(self):
        """Manejar error de cámara"""
        self.status_label.configure(
            text="🔴 Error de Cámara",
            text_color="red"
        )
        self.camera_label.configure(
            text="❌ No se pudo conectar a la cámara\n\nVerifique que:\n• La cámara esté conectada\n• No esté en uso por otra aplicación\n• Los permisos son correctos"
        )
        self.start_button.configure(state="disabled")
    
    def _start_camera_display(self):
        """Iniciar display de cámara"""
        if self._stop_updating:
            return
        
        self._update_thread = threading.Thread(target=self._camera_update_loop, daemon=True)
        self._update_thread.start()
    
    def _camera_update_loop(self):
        """Bucle de actualización de cámara"""
        while not self._stop_updating and self._camera_connected:
            try:
                # Obtener frame actual (simulado - en realiad el servicio lo proporcionaría)
                if self.barcode_service._camera:
                    ret, frame = self.barcode_service._camera.read()
                    if ret and frame is not None:
                        self._last_frame = frame
                        self._update_camera_display(frame)
                
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                self.logger.error(f"Error actualizando display de cámara: {e}")
                time.sleep(0.1)
    
    def _update_camera_display(self, frame):
        """Actualizar display de cámara en el thread principal"""
        try:
            # Redimensionar frame
            display_size = (400, 300)
            resized_frame = cv2.resize(frame, display_size)
            
            # Convertir a PIL Image
            image = Image.fromarray(cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB))
            photo = ImageTk.PhotoImage(image)
            
            # Actualizar label
            self.camera_label.configure(image=photo)
            self.camera_label.image = photo  # Guardar referencia
            
        except Exception as e:
            self.logger.error(f"Error actualizando display: {e}")
    
    def _toggle_scanning(self):
        """Iniciar/detener escaneo"""
        if not self._scanning:
            self._start_scanning()
        else:
            self._stop_scanning()
    
    def _start_scanning(self):
        """Iniciar escaneo"""
        try:
            if self.barcode_service.start_scanning():
                self._scanning = True
                self.start_button.configure(
                    text="⏸️ Detener Escaneo"
                )
                self.status_label.configure(
                    text="🟢 Escaneando",
                    text_color="green"
                )
                self._start_stats_update()
                self.logger.info("Escaneo iniciado")
            else:
                messagebox.showerror("Error", "No se pudo iniciar el escaneo")
        except Exception as e:
            self.logger.error(f"Error iniciando escaneo: {e}")
            messagebox.showerror("Error", f"No se pudo iniciar el escaneo: {e}")
    
    def _stop_scanning(self):
        """Detener escaneo"""
        try:
            self.barcode_service.stop_scanning()
            self._scanning = False
            self.start_button.configure(
                text="▶️ Iniciar Escaneo"
            )
            self.status_label.configure(
                text="🟡 Conectado",
                text_color="orange"
            )
            self.logger.info("Escaneo detenido")
        except Exception as e:
            self.logger.error(f"Error deteniendo escaneo: {e}")
    
    def _on_barcode_detected(self, result: BarcodeScanResult):
        """Manejar detección de código de barras"""
        self.logger.info(f"Código detectado: {result.barcode_type} - {result.data}")
        
        # Buscar producto en inventario
        try:
            producto = self.inventario_service.obtener_producto_por_codigo_barras(result.data)
            if producto:
                self._add_recent_scan(producto)
                
                # Ejecutar callback personalizado
                if self.on_barcode_scanned:
                    self.after(0, lambda: self.on_barcode_scanned(producto))
            else:
                self._show_barcode_notification(result.data, "Producto no encontrado")
                
        except Exception as e:
            self.logger.error(f"Error buscando producto: {e}")
            self._show_barcode_notification(result.data, f"Error: {e}")
    
    def _add_recent_scan(self, producto):
        """Agregar producto a escaneos recientes"""
        current_time = time.time()
        
        # Eliminar escaneos antiguos
        self._scanned_products = {
            pid: timestamp for pid, timestamp in self._scanned_products.items()
            if current_time - timestamp < 60  # Mantener por 1 minuto
        }
        
        # Agregar nuevo escaneo si no está en cooldown
        if producto.id not in self._scanned_products:
            self._scanned_products[producto.id] = current_time
            
            # Crear widget para el producto
            self._create_product_widget(producto)
    
    def _create_product_widget(self, producto):
        """Crear widget para producto escaneado"""
        try:
            # Frame para el producto
            product_frame = ctk.CTkFrame(self.recent_frame)
            product_frame.pack(fill="x", padx=5, pady=2)
            
            # Nombre del producto
            name_label = ctk.CTkLabel(
                product_frame,
                text=producto.nombre[:25],
                font=ctk.CTkFont(size=11, weight="bold")
            )
            name_label.pack(side="left", padx=5)
            
            # Precio
            price_label = ctk.CTkLabel(
                product_frame,
                text=f"${producto.precio:.2f}",
                font=ctk.CTkFont(size=10),
                text_color="green"
            )
            price_label.pack(side="right", padx=5)
            
            # Stock
            stock_color = "orange" if producto.stock <= 10 else "gray"
            stock_label = ctk.CTkLabel(
                product_frame,
                text=f"Stock: {producto.stock}",
                font=ctk.CTkFont(size=9),
                text_color=stock_color
            )
            stock_label.pack(side="right", padx=5)
            
            # Auto-eliminar después de 5 segundos
            self.after(5000, lambda: product_frame.destroy())
            
        except Exception as e:
            self.logger.error(f"Error creando widget de producto: {e}")
    
    def _show_barcode_notification(self, barcode_data: str, message: str):
        """Mostrar notificación de código de barras"""
        try:
            notification = ctk.CTkToplevel(self.parent)
            notification.title("Código Detectado")
            notification.geometry("400x150")
            notification.transient(self.parent)
            notification.grab_set()
            
            # Centrar
            notification.geometry("+%d+%d" % (
                self.parent.winfo_rootx() + 50,
                self.parent.winfo_rooty() + 50
            ))
            
            # Contenido
            ctk.CTkLabel(
                notification,
                text="📷 Código de Barras Detectado",
                font=ctk.CTkFont(size=14, weight="bold")
            ).pack(pady=(20, 10))
            
            ctk.CTkLabel(
                notification,
                text=f"Código: {barcode_data}",
                font=ctk.CTkFont(size=12, family="monospace")
            ).pack(pady=5)
            
            ctk.CTkLabel(
                notification,
                text=message,
                font=ctk.CTkFont(size=11),
                text_color="orange"
            ).pack(pady=5)
            
            ctk.CTkButton(
                notification,
                text="Aceptar",
                command=notification.destroy,
                width=100
            ).pack(pady=20)
            
            # Auto-cerrar después de 3 segundos
            notification.after(3000, notification.destroy)
            
        except Exception as e:
            self.logger.error(f"Error mostrando notificación: {e}")
    
    def _start_stats_update(self):
        """Iniciar actualización de estadísticas"""
        self._update_stats()
    
    def _update_stats(self):
        """Actualizar estadísticas display"""
        if not self._scanning:
            return
        
        try:
            stats = self.barcode_service.get_stats()
            
            # Crear texto de estadísticas
            stats_text = f"""Total Escaneos: {stats.get('total_scans', 0)}
Exitosos: {stats.get('successful_scans', 0)}
Fallidos: {stats.get('failed_scans', 0)}
Tasa Éxito: {stats.get('success_rate', 0):.1%}
Pendientes: {stats.get('pending_results', 0)}

Formatos Detectados:
"""
            
            for format_type, count in stats.get('formats_detected', {}).items():
                stats_text += f"  {format_type}: {count}\n"
            
            # Actualizar widget
            self.stats_text.delete("1.0", "end")
            self.stats_text.insert("1.0", stats_text)
            
            # Actualizar cada 2 segundos
            self.after(2000, self._update_stats)
            
        except Exception as e:
            self.logger.error(f"Error actualizando estadísticas: {e}")
            self.after(5000, self._update_stats)  # Reintentar en 5 segundos
    
    def _on_scan_mode_changed(self, value):
        """Manejar cambio de modo de escaneo"""
        try:
            if hasattr(self, 'scanner_frame') and self.scanner_frame:
                self.scanner_frame.barcode_service.set_scan_mode(value)
            self.logger.info(f"Modo de escaneo cambiado: {value}")
            
            # Actualizar visibilidad de controles de cámara
            self._update_camera_controls_visibility(value)
            
            # Actualizar estado de dispositivo
            self._update_device_status(value)
            
        except Exception as e:
            self.logger.error(f"Error cambiando modo de escaneo: {e}")
    
    def _update_camera_controls_visibility(self, mode: str):
        """Actualizar visibilidad de controles de cámara según modo"""
        try:
            if hasattr(self, 'camera_combo') and hasattr(self, 'resolution_combo'):
                if mode == 'keyboard':
                    # Ocultar controles de cámara en modo teclado
                    self.camera_combo.pack_forget()
                    self.resolution_combo.pack_forget()
                else:
                    # Mostrar controles de cámara en modo auto o cámara
                    if not hasattr(self, '_camera_controls_hidden'):
                        self.camera_combo.pack(pady=(5, 5))
                        self.resolution_combo.pack(pady=(5, 10))
        except Exception as e:
            self.logger.error(f"Error actualizando visibilidad de controles: {e}")
    
    def _update_device_status(self, mode: str):
        """Actualizar etiqueta de estado del dispositivo"""
        try:
            if hasattr(self, 'device_status_label'):
                if mode == 'auto':
                    self.device_status_label.configure(text="🔍 Detectando automáticamente...")
                elif mode == 'camera':
                    self.device_status_label.configure(text="📷 Modo cámara activado")
                elif mode == 'keyboard':
                    self.device_status_label.configure(text="⌨️ Esperando escáner USB/Infrarrojo...")
                    
                # Obtener dispositivos detectados
                if hasattr(self, 'scanner_frame') and self.scanner_frame:
                    devices = self.scanner_frame.barcode_service.get_available_devices()
                    if devices:
                        device_names = [d.name for d in devices]
                        status_text = f"✅ Dispositivos: {', '.join(device_names)}"
                        self.device_status_label.configure(text=status_text)
                        
        except Exception as e:
            self.logger.error(f"Error actualizando estado del dispositivo: {e}")
    
    def _on_camera_changed(self, value):
        """Manejar cambio de cámara"""
        self.camera_index = int(value)
        self.logger.info(f"Cámara seleccionada: {self.camera_index}")
    
    def _on_resolution_changed(self, value):
        """Manejar cambio de resolución"""
        parts = value.split('x')
        self.resolution = (int(parts[0]), int(parts[1]))
        self.logger.info(f"Resolución seleccionada: {self.resolution}")
    
    def _apply_config(self):
        """Aplicar configuración"""
        try:
            # Validar cooldown
            try:
                cooldown = float(self.cooldown_var.get())
                if cooldown < 0:
                    raise ValueError("El cooldown debe ser mayor o igual a 0")
            except ValueError:
                messagebox.showerror("Error", "El cooldown debe ser un número válido mayor o igual a 0")
                return
            
            # Detener escaneo si está activo
            was_scanning = self._scanning
            if self._scanning:
                self._stop_scanning()
            
            # Aplicar configuración
            self.barcode_service.set_camera_config(
                camera_index=self.camera_index,
                resolution=self.resolution
            )
            self.barcode_service.set_scan_cooldown(cooldown)
            
            # Reiniciar cámara
            self._stop_updating = True
            if self._update_thread and self._update_thread.is_alive():
                self._update_thread.join(timeout=1)
            self._stop_updating = False
            
            # Limpiar cámara
            self._cleanup_camera()
            
            # Re-inicializar
            self._camera_connected = False
            self._initialize_camera_async()
            
            # Reiniciar escaneo si estaba activo
            if was_scanning:
                self.after(2000, self._start_scanning)
            
            messagebox.showinfo("Configuración", "Configuración aplicada exitosamente")
            
        except Exception as e:
            self.logger.error(f"Error aplicando configuración: {e}")
            messagebox.showerror("Error", f"No se pudo aplicar la configuración: {e}")
    
    def _cleanup_camera(self):
        """Limpiar recursos de cámara"""
        try:
            if self._update_thread and self._update_thread.is_alive():
                self._stop_updating = True
                self._update_thread.join(timeout=2)
            
            self.barcode_service.stop_scanning()
            self._camera_connected = False
            
        except Exception as e:
            self.logger.error(f"Error limpiando cámara: {e}")
    
    def on_closing(self):
        """Manejar cierre del frame"""
        try:
            self._stop_updating = True
            self._cleanup_camera()
        except Exception as e:
            self.logger.error(f"Error en cierre: {e}")


class BarcodeScanDialog(ctk.CTkToplevel):
    """Diálogo modal para escaneo rápido de productos"""
    
    def __init__(self, parent, product_callback: Callable):
        super().__init__(parent)
        
        self.parent = parent
        self.product_callback = product_callback
        self.logger = get_logger('barcode_dialog')
        
        # Configuración de diálogo
        self.title("📷 Escanear Producto")
        self.geometry("800x600")
        self.resizable(False, False)
        
        # Hacer modal (con manejo de errores)
        try:
            self.transient(parent)
            self.grab_set()
        except Exception as e:
            self.logger.warning(f"No se pudo hacer modal el diálogo: {e}")
        
        # Centrar en pantalla padre
        self._center_dialog()
        
        # Crear UI
        self._create_widgets()
        
        # Callback para productos
        self.scanner_frame.on_barcode_scanned = self._on_product_scanned
    
    def _center_dialog(self):
        """Centrar diálogo en ventana padre"""
        try:
            self.parent.update_idletasks()
            parent_x = self.parent.winfo_x()
            parent_y = self.parent.winfo_y()
            parent_width = self.parent.winfo_width()
            parent_height = self.parent.winfo_height()
            
            dialog_width = 800
            dialog_height = 600
            
            x = parent_x + (parent_width // 2) - (dialog_width // 2)
            y = parent_y + (parent_height // 2) - (dialog_height // 2)
            
            self.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
        except Exception as e:
            # Fallback: centrar en pantalla si el padre no está disponible
            try:
                screen_width = self.winfo_screenwidth()
                screen_height = self.winfo_screenheight()
                dialog_width = 800
                dialog_height = 600
                
                x = (screen_width // 2) - (dialog_width // 2)
                y = (screen_height // 2) - (dialog_height // 2)
                
                self.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
            except Exception as fallback_e:
                # Último recurso: posición por defecto
                self.geometry("800x600+100+100")
    
    def _create_widgets(self):
        """Crear widgets del diálogo"""
        try:
            # Frame principal
            main_frame = ctk.CTkFrame(self)
            main_frame.pack(fill="both", expand=True, padx=20, pady=20)
            
            # Scanner frame
            self.scanner_frame = BarcodeScannerFrame(main_frame, self._on_product_scanned)
            self.scanner_frame.pack(fill="both", expand=True)
            
            # Frame de botones inferior
            button_frame = ctk.CTkFrame(main_frame)
            button_frame.pack(fill="x", pady=(10, 0))
            
            # Botón de cierre
            close_button = ctk.CTkButton(
                button_frame,
                text="❌ Cerrar",
                command=self._on_close,
                width=100
            )
            close_button.pack(side="right", padx=10)
            
            # Botón de entrada manual
            manual_button = ctk.CTkButton(
                button_frame,
                text="⌨️ Entrada Manual",
                command=self._on_manual_entry,
                width=120
            )
            manual_button.pack(side="right", padx=10)
            
        except Exception as e:
            self.logger.error(f"Error creando widgets del diálogo: {e}")
            # Widget básico de error si falla la creación
            error_frame = ctk.CTkFrame(self)
            error_frame.pack(fill="both", expand=True, padx=20, pady=20)
            
            error_label = ctk.CTkLabel(
                error_frame,
                text=f"Error al inicializar el escáner:\n{str(e)}",
                text_color="red"
            )
            error_label.pack(pady=20)
            
            close_button = ctk.CTkButton(
                error_frame,
                text="Cerrar",
                command=self._on_close
            )
            close_button.pack(pady=10)
    
    def _on_product_scanned(self, producto):
        """Manejar producto escaneado"""
        # Ejecutar callback con producto
        if self.product_callback:
            self.product_callback(producto)
        
        # Mostrar confirmación
        self._show_confirmation(producto)
    
    def _show_confirmation(self, producto):
        """Mostrar confirmación de producto escaneado"""
        try:
            confirmation = ctk.CTkToplevel(self)
            confirmation.title("Producto Escaneado")
            confirmation.geometry("400x200")
            confirmation.transient(self)
            confirmation.grab_set()
            
            # Centrar en diálogo principal
            x = self.winfo_x() + 200
            y = self.winfo_y() + 150
            confirmation.geometry(f"+{x}+{y}")
            
            # Contenido
            ctk.CTkLabel(
                confirmation,
                text="✅ Producto Escaneado Exitosamente",
                font=ctk.CTkFont(size=16, weight="bold")
            ).pack(pady=20)
            
            ctk.CTkLabel(
                confirmation,
                text=f"{producto.nombre}",
                font=ctk.CTkFont(size=14)
            ).pack(pady=10)
            
            ctk.CTkLabel(
                confirmation,
                text=f"${producto.precio:.2f} | Stock: {producto.stock}",
                font=ctk.CTkFont(size=12)
            ).pack(pady=5)
            
            ctk.CTkButton(
                confirmation,
                text="Aceptar",
                command=confirmation.destroy,
                width=100
            ).pack(pady=20)
            
            # Auto-cerrar después de 2 segundos
            confirmation.after(2000, confirmation.destroy)
            
        except Exception as e:
            self.logger.error(f"Error mostrando confirmación: {e}")
    
    def _on_manual_entry(self):
        """Manejar entrada manual de código"""
        try:
            # Crear diálogo de entrada manual
            entry_dialog = ctk.CTkInputDialog(
                text="Ingrese el código de barras manualmente:",
                title="Entrada Manual"
            )
            
            barcode = entry_dialog.get_input()
            if barcode:
                # Buscar producto
                from ..services.inventario_sql import InventarioManager
                inventario = InventarioManager()
                
                producto = inventario.obtener_producto_por_codigo_barras(barcode.strip())
                if producto:
                    self._on_product_scanned(producto)
                else:
                    messagebox.showinfo("Búsqueda", f"No se encontró producto con código: {barcode}")
                    
        except Exception as e:
            self.logger.error(f"Error en entrada manual: {e}")
            messagebox.showerror("Error", f"No se pudo procesar la entrada manual: {e}")
    
    def _on_close(self):
        """Manejar cierre del diálogo"""
        self.scanner_frame.on_closing()
        self.destroy()


# Instancia global
barcode_scanner_service = BarcodeReaderService()