"""
Componente de diálogo de progreso para operaciones largas
"""
import threading
import time
import customtkinter as ctk
from typing import Optional, Callable


class ProgressDialog(ctk.CTkToplevel):
    """Diálogo modal para mostrar progreso de operaciones largas"""
    
    def __init__(self, parent, title: str = "Procesando...", width: int = 400, height: int = 200):
        super().__init__(parent)
        
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        
        # Hacer modal
        self.transient(parent)
        self.grab_set()
        
        # Centrar en pantalla padre
        self._center_on_parent(parent)
        
        # Variables de control
        self._cancelled = False
        self._current_progress = 0.0
        self._max_progress = 100.0
        
        # Crear UI
        self._create_widgets()
        
        # Configurar protocolo de cierre
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
    
    def _center_on_parent(self, parent):
        """Centrar el diálogo en la ventana padre"""
        parent.update_idletasks()
        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_width = parent.winfo_width()
        parent_height = parent.winfo_height()
        
        dialog_width = 400
        dialog_height = 200
        
        x = parent_x + (parent_width // 2) - (dialog_width // 2)
        y = parent_y + (parent_height // 2) - (dialog_height // 2)
        
        self.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
    
    def _create_widgets(self):
        """Crear los widgets del diálogo"""
        # Frame principal
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Label de estado
        self.status_label = ctk.CTkLabel(
            main_frame,
            text="Iniciando operación...",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.status_label.pack(pady=(0, 20))
        
        # Label de detalles
        self.details_label = ctk.CTkLabel(
            main_frame,
            text="",
            font=ctk.CTkFont(size=12)
        )
        self.details_label.pack(pady=(0, 15))
        
        # Barra de progreso
        self.progress_bar = ctk.CTkProgressBar(main_frame, width=300)
        self.progress_bar.pack(pady=(0, 15))
        self.progress_bar.set(0)
        
        # Label de porcentaje
        self.percentage_label = ctk.CTkLabel(
            main_frame,
            text="0%",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.percentage_label.pack(pady=(0, 15))
        
        # Frame de botones
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(fill="x", pady=(10, 0))
        
        # Botón de cancelar
        self.cancel_button = ctk.CTkButton(
            button_frame,
            text="Cancelar",
            command=self._on_cancel,
            width=100
        )
        self.cancel_button.pack(side="right", padx=(10, 0))
        
        # Botón de minimizar
        self.minimize_button = ctk.CTkButton(
            button_frame,
            text="Minimizar",
            command=self._on_minimize,
            width=100
        )
        self.minimize_button.pack(side="right")
    
    def update_progress(self, value: float, status: str = "", details: str = ""):
        """Actualizar el progreso"""
        if self._cancelled:
            return False
        
        # Actualizar valor
        self._current_progress = max(0, min(self._max_progress, value))
        percentage = (self._current_progress / self._max_progress) * 100
        
        # Actualizar UI en thread principal
        self.after(0, self._update_ui, percentage, status, details)
        return True
    
    def _update_ui(self, percentage: float, status: str, details: str):
        """Actualizar UI (debe ejecutarse en thread principal)"""
        self.progress_bar.set(percentage / 100)
        self.percentage_label.configure(text=f"{percentage:.1f}%")
        
        if status:
            self.status_label.configure(text=status)
        
        if details:
            self.details_label.configure(text=details)
        
        # Cerrar automáticamente si se completa
        if percentage >= 100:
            self.after(1000, self._on_complete)
    
    def set_max_progress(self, max_value: float):
        """Establecer el valor máximo del progreso"""
        self._max_progress = max_value
    
    def _on_cancel(self):
        """Manejar cancelación"""
        self._cancelled = True
        self.status_label.configure(text="Operación cancelada")
        self.cancel_button.configure(state="disabled")
        
        # Cerrar después de un breve momento
        self.after(1500, self.destroy)
    
    def _on_minimize(self):
        """Minimizar el diálogo"""
        self.iconify()
    
    def _on_complete(self):
        """Manejar completado"""
        self.status_label.configure(text="¡Operación completada!")
        self.cancel_button.configure(text="Cerrar", command=self.destroy)
    
    def is_cancelled(self) -> bool:
        """Verificar si la operación fue cancelada"""
        return self._cancelled
    
    def run_operation(self, operation_func: Callable, *args, **kwargs):
        """Ejecutar operación en thread separado"""
        def run_in_thread():
            try:
                # Ejecutar operación con callback de progreso
                if hasattr(operation_func, '__code__') and 'progress_callback' in operation_func.__code__.co_varnames:
                    kwargs['progress_callback'] = self.update_progress
                
                result = operation_func(*args, **kwargs)
                
                # Operación completada exitosamente
                if not self._cancelled:
                    self.after(0, lambda: self._on_operation_complete(result, None))
                    
            except Exception as e:
                # Error en la operación
                if not self._cancelled:
                    self.after(0, lambda: self._on_operation_complete(None, e))
        
        # Iniciar thread
        thread = threading.Thread(target=run_in_thread, daemon=True)
        thread.start()
        
        # Mostrar diálogo y esperar
        self.wait_window()
    
    def _on_operation_complete(self, result, error):
        """Manejar completado de operación"""
        if error:
            self.status_label.configure(text=f"Error: {str(error)}")
            self.percentage_label.configure(text="Error")
        else:
            self.status_label.configure(text="¡Operación completada!")
            self.percentage_label.configure(text="100%")
            self.progress_bar.set(1.0)
        
        # Cambiar botón a cerrar
        self.cancel_button.configure(text="Cerrar", command=self.destroy)


class SimpleProgressDialog:
    """Versión simplificada para operaciones rápidas"""
    
    def __init__(self, parent, title: str = "Procesando..."):
        self.dialog = ProgressDialog(parent, title)
        self._step_count = 0
        self._current_step = 0
    
    def set_steps(self, count: int):
        """Establecer número de pasos"""
        self._step_count = count
        self._current_step = 0
        self.dialog.set_max_progress(count)
    
    def next_step(self, description: str = ""):
        """Avanzar al siguiente paso"""
        self._current_step += 1
        percentage = (self._current_step / self._step_count) * 100
        self.dialog.update_progress(
            self._current_step,
            status=f"Paso {self._current_step} de {self._step_count}",
            details=description
        )
    
    def close(self):
        """Cerrar el diálogo"""
        self.dialog.destroy()
    
    def is_cancelled(self) -> bool:
        """Verificar si fue cancelado"""
        return self.dialog.is_cancelled()


def show_progress_dialog(parent, title: str = "Procesando...") -> ProgressDialog:
    """Función de conveniencia para mostrar diálogo de progreso"""
    dialog = ProgressDialog(parent, title)
    return dialog


def run_with_progress(parent, operation_func: Callable, title: str = "Procesando...", *args, **kwargs):
    """Función de conveniencia para ejecutar operación con diálogo de progreso"""
    dialog = show_progress_dialog(parent, title)
    dialog.run_operation(operation_func, *args, **kwargs)