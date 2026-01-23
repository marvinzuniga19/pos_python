import customtkinter as ctk
from tkinter import messagebox, filedialog
import os
from typing import Optional

from pos_system.services.invoice_generator import invoice_generator
from config.database import SessionLocal, Venta

class InvoiceDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        
        self.parent = parent
        self.selected_venta_id = None
        
        self.title("Generar Factura")
        self.geometry("800x600")
        self.resizable(True, True)
        
        # Centrar ventana
        self.center_window()
        
        self.setup_ui()
        self.load_recent_sales()
    
    def center_window(self):
        """Centrar ventana en pantalla"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
    
    def setup_ui(self):
        """Configurar interfaz de facturación"""
        # Frame principal
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(padx=20, pady=20, fill="both", expand=True)
        
        # Título
        title_label = ctk.CTkLabel(
            main_frame,
            text="🧾 Generador de Facturas",
            font=ctk.CTkFont(size=18, weight="bold")
        )
        title_label.pack(pady=(0, 20))
        
        # Frame de selección
        selection_frame = ctk.CTkFrame(main_frame)
        selection_frame.pack(fill="x", pady=(0, 20))
        
        # Botones de opción
        button_frame = ctk.CTkFrame(selection_frame)
        button_frame.pack(pady=10)
        
        recent_btn = ctk.CTkButton(
            button_frame,
            text="📋 Ventas Recientes",
            command=self.show_recent_sales,
            width=200
        )
        recent_btn.pack(side="left", padx=5)
        
        search_btn = ctk.CTkButton(
            button_frame,
            text="🔍 Buscar Venta",
            command=self.show_search_dialog,
            width=200
        )
        search_btn.pack(side="left", padx=5)
        
        # Frame de lista de ventas
        list_frame = ctk.CTkFrame(main_frame)
        list_frame.pack(fill="both", expand=True, pady=(0, 20))
        
        # Título de lista
        list_title = ctk.CTkLabel(
            list_frame,
            text="Ventas Disponibles",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        list_title.pack(pady=10)
        
        # Scrollable frame para ventas
        self.sales_frame = ctk.CTkScrollableFrame(list_frame, height=400)
        self.sales_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Frame de botones de acción
        action_frame = ctk.CTkFrame(main_frame)
        action_frame.pack(fill="x")
        
        # Botones principales
        main_buttons = ctk.CTkFrame(action_frame)
        main_buttons.pack(pady=10)
        
        generate_btn = ctk.CTkButton(
            main_buttons,
            text="🧾 Generar Factura",
            command=self.generate_invoice,
            width=150,
            height=40,
            fg_color="green",
            hover_color="darkgreen"
        )
        generate_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(
            main_buttons,
            text="❌ Cancelar",
            command=self.destroy,
            width=150,
            height=40
        )
        cancel_btn.pack(side="left", padx=5)
    
    def load_recent_sales(self):
        """Cargar ventas recientes"""
        self.clear_sales_list()
        
        try:
            sales_data = invoice_generator.get_recent_sales_for_invoicing(20)
            
            if not sales_data:
                self.show_no_sales_message()
                return
            
            for sale in sales_data:
                self.add_sale_item(sale)
                
        except Exception as e:
            messagebox.showerror("Error", f"Error cargando ventas: {str(e)}")
    
    def add_sale_item(self, sale: dict):
        """Agregar un item de venta a la lista"""
        # Frame para la venta
        item_frame = ctk.CTkFrame(self.sales_frame)
        item_frame.pack(fill="x", padx=5, pady=3)
        
        # Información de la venta
        info_frame = ctk.CTkFrame(item_frame)
        info_frame.pack(fill="x", padx=10, pady=10)
        
        # ID y fecha
        header_frame = ctk.CTkFrame(info_frame)
        header_frame.pack(fill="x")
        
        id_label = ctk.CTkLabel(
            header_frame,
            text=f"ID: {sale['id'][:8]}",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        id_label.pack(side="left")
        
        date_label = ctk.CTkLabel(
            header_frame,
            text=f"Fecha: {sale['fecha']}",
            font=ctk.CTkFont(size=10)
        )
        date_label.pack(side="right")
        
        # Detalles
        details_frame = ctk.CTkFrame(info_frame)
        details_frame.pack(fill="x", pady=(5, 0))
        
        customer_label = ctk.CTkLabel(
            details_frame,
            text=f"Cliente: {sale['cliente']}",
            font=ctk.CTkFont(size=11)
        )
        customer_label.pack(side="left")
        
        total_label = ctk.CTkLabel(
            details_frame,
            text=f"Total: ${sale['total']:.2f}",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="green"
        )
        total_label.pack(side="right")
        
        # Cajero
        cashier_label = ctk.CTkLabel(
            details_frame,
            text=f"Cajero: {sale['cajero']}",
            font=ctk.CTkFont(size=9),
            text_color="gray"
        )
        cashier_label.pack(side="left", padx=(20, 0))
        
        # Botón de selección
        select_btn = ctk.CTkButton(
            item_frame,
            text="Seleccionar",
            command=lambda: self.select_sale(sale['id']),
            width=100
        )
        select_btn.pack(pady=(0, 10))
    
    def select_sale(self, venta_id: str):
        """Seleccionar una venta para facturar"""
        self.selected_venta_id = venta_id
        
        # Resaltar visualmente el item seleccionado
        messagebox.showinfo(
            "Venta Seleccionada", 
            f"Venta ID: {venta_id[:8]} seleccionada para facturar.\n\nHaga clic en 'Generar Factura' para continuar."
        )
    
    def generate_invoice(self):
        """Generar factura para la venta seleccionada"""
        if not self.selected_venta_id:
            messagebox.showwarning("Sin Selección", "Por favor seleccione una venta para generar la factura.")
            return
        
        try:
            # Mostrar diálogo de guardar
            save_path = filedialog.asksaveasfilename(
                title="Guardar Factura",
                defaultextension=".pdf",
                filetypes=[
                    ("PDF files", "*.pdf"),
                    ("All files", "*.*")
                ],
                initialfile=f"factura_{self.selected_venta_id[:8]}.pdf"
            )
            
            if not save_path:
                return  # Usuario canceló
            
            # Generar factura
            generated_path = invoice_generator.generate_invoice(self.selected_venta_id, save_path)
            
            # Mostrar éxito
            messagebox.showinfo(
                "Factura Generada",
                f"Factura generada exitosamente:\n\n{generated_path}\n\n¿Desea abrir el archivo?"
            )
            
            # Preguntar si abrir el PDF
            if messagebox.askyesno("Abrir PDF", "¿Desea abrir la factura generada?"):
                import subprocess
                try:
                    if os.name == 'nt':  # Windows
                        os.startfile(generated_path)
                    elif os.name == 'posix':  # macOS/Linux
                        subprocess.run(['xdg-open', generated_path])
                except:
                    messagebox.showinfo("Información", f"Factura guardada en:\n{generated_path}")
            
            self.destroy()
            
        except Exception as e:
            messagebox.showerror("Error", f"Error generando factura: {str(e)}")
    
    def show_search_dialog(self):
        """Mostrar diálogo de búsqueda de ventas"""
        search_dialog = ctk.CTkToplevel(self)
        search_dialog.title("Buscar Venta")
        search_dialog.geometry("500x200")
        
        # Centrar
        search_dialog.transient(self)
        search_dialog.grab_set()
        
        # Frame principal
        main_frame = ctk.CTkFrame(search_dialog)
        main_frame.pack(padx=20, pady=20, fill="both", expand=True)
        
        # Campo de búsqueda
        label = ctk.CTkLabel(main_frame, text="Buscar por ID de Venta:")
        label.pack(pady=(0, 10))
        
        entry = ctk.CTkEntry(main_frame, width=300)
        entry.pack(pady=(0, 20))
        entry.focus_set()
        
        def search_sale():
            search_term = entry.get().strip()
            if not search_term:
                messagebox.showwarning("Búsqueda Vacía", "Ingrese un ID de venta para buscar.")
                return
            
            # Buscar venta en base de datos
            db = SessionLocal()
            try:
                venta = db.query(Venta).filter(Venta.id.like(f"%{search_term}%")).first()
                if venta:
                    self.selected_venta_id = str(venta.id)
                    messagebox.showinfo("Venta Encontrada", f"Venta encontrada: {venta.id[:8]}")
                    search_dialog.destroy()
                else:
                    messagebox.showwarning("No Encontrada", f"No se encontró venta con ID: {search_term}")
            finally:
                db.close()
        
        # Botones
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack()
        
        search_btn = ctk.CTkButton(button_frame, text="Buscar", command=search_sale, width=100)
        search_btn.pack(side="left", padx=5)
        
        cancel_btn = ctk.CTkButton(button_frame, text="Cancelar", command=search_dialog.destroy, width=100)
        cancel_btn.pack(side="left", padx=5)
        
        # Bind Enter key
        entry.bind('<Return>', lambda event: search_sale())
    
    def show_recent_sales(self):
        """Mostrar ventas recientes"""
        self.load_recent_sales()
    
    def show_no_sales_message(self):
        """Mostrar mensaje cuando no hay ventas"""
        no_sales_frame = ctk.CTkFrame(self.sales_frame)
        no_sales_frame.pack(expand=True)
        
        message = ctk.CTkLabel(
            no_sales_frame,
            text="No hay ventas disponibles para facturar.",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        message.pack(pady=50)
    
    def clear_sales_list(self):
        """Limpiar la lista de ventas"""
        for widget in self.sales_frame.winfo_children():
            widget.destroy()