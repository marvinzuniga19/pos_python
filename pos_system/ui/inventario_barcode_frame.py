"""
Frame de inventario con soporte de códigos de barras
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from typing import Dict, Any
from tkinter import ttk

from ..services.inventario_barcode import inventory_barcode_service
from ..ui.barcode_scanner import BarcodeScanDialog
from ..logging_config import get_logger


class InventarioBarcodeFrame(ctk.CTkFrame):
    """Frame de inventario con soporte completo de códigos de barras"""
    
    def __init__(self, parent, inventario_manager, barcode_service):
        super().__init__(parent)
        
        self.inventario_manager = inventario_manager
        self.barcode_service = barcode_service
        self.logger = get_logger('inventario_barcode_ui')
        
        self.producto_seleccionado = None
        self.setup_ui()
        self.cargar_productos()
        
        # Agregar callback para escaneos
        self.barcode_service.add_scan_callback(self.on_barcode_event)
        
    def setup_ui(self):
        """Configurar la interfaz de usuario"""
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Título
        title = ctk.CTkLabel(
            self, 
            text="📦 Inventario con Códigos de Barras", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10))
        
        # Toolbar con escáner
        self.setup_toolbar()
        
        # Lista de productos
        self.setup_productos_lista()
        
        # Formulario de producto
        self.setup_formulario()
        
        # Panel de estadísticas
        self.setup_estadisticas()
    
    def setup_toolbar(self):
        """Configurar la barra de herramientas"""
        toolbar = ctk.CTkFrame(self)
        toolbar.grid(row=1, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        
        # Botón de nuevo producto
        self.new_button = ctk.CTkButton(
            toolbar,
            text="➕ Nuevo Producto",
            command=self.nuevo_producto_manual,
            height=40,
            width=150,
            fg_color="#2196F3",
            hover_color="#1976D2"
        )
        self.new_button.grid(row=0, column=0, padx=5, pady=5)
        
        # Botón de escaneo
        self.scan_button = ctk.CTkButton(
            toolbar,
            text="📷 Escanear",
            command=self.open_barcode_scanner,
            height=40,
            width=120,
            fg_color="#4CAF50",
            hover_color="#45a049"
        )
        self.scan_button.grid(row=0, column=1, padx=5, pady=5)
        
        # Entrada manual
        self.manual_entry = ctk.CTkEntry(
            toolbar,
            placeholder_text="Ingrese código manualmente...",
            width=200
        )
        self.manual_entry.grid(row=0, column=2, padx=5, pady=5)
        self.manual_entry.bind("<Return>", self.on_manual_scan)
        
        # Botón de búsqueda
        self.search_button = ctk.CTkButton(
            toolbar,
            text="🔍",
            command=self.on_manual_scan,
            width=40
        )
        self.search_button.grid(row=0, column=3, padx=(0, 20), pady=5)
        
        # Botón de configuración
        self.config_button = ctk.CTkButton(
            toolbar,
            text="⚙️",
            command=self.show_configuracion,
            width=40
        )
        self.config_button.grid(row=0, column=4, pady=5)
        
        # Estadísticas rápidas
        self.stats_label = ctk.CTkLabel(
            toolbar,
            text="📊 Escaneos: 0 | Éxito: 0%",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        self.stats_label.grid(row=0, column=5, padx=(10, 0), pady=5, sticky="e")
        
        # Actualizar estadísticas periódicamente
        self.actualizar_estadisticas_periodicamente()
    
    def setup_productos_lista(self):
        """Configurar la lista de productos"""
        lista_frame = ctk.CTkFrame(self)
        lista_frame.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        lista_frame.grid_columnconfigure(0, weight=1)
        lista_frame.grid_rowconfigure(0, weight=1)
        
        # Treeview con estilo personalizado
        from tkinter import ttk
        style = ttk.Style()
        style.configure("Barcode.Treeview", 
                       background="#2B2B2B",
                       foreground="white",
                       fieldbackground="#2B2B2B")
        style.configure("Barcode.Treeview.Heading",
                       background="#1F1F1F",
                       foreground="white")
        
        self.productos_tree = ttk.Treeview(
            lista_frame,
            columns=("codigo", "nombre", "precio", "stock", "categoria", "barcode"),
            show="headings",
            style="Barcode.Treeview"
        )
        
        # Configurar columnas
        self.productos_tree.heading("codigo", text="ID")
        self.productos_tree.heading("nombre", text="Nombre")
        self.productos_tree.heading("precio", text="Precio")
        self.productos_tree.heading("stock", text="Stock")
        self.productos_tree.heading("categoria", text="Categoría")
        self.productos_tree.heading("barcode", text="Código")
        
        self.productos_tree.column("codigo", width=80)
        self.productos_tree.column("nombre", width=250)
        self.productos_tree.column("precio", width=100)
        self.productos_tree.column("stock", width=80)
        self.productos_tree.column("categoria", width=150)
        self.productos_tree.column("barcode", width=120)
        
        self.productos_tree.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.productos_tree.bind("<<TreeviewSelect>>", self.on_producto_seleccionado)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(lista_frame, orient="vertical", command=self.productos_tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.productos_tree.configure(yscrollcommand=scrollbar.set)
    
    def setup_formulario(self):
        """Configurar el formulario de edición"""
        form_frame = ctk.CTkFrame(self)
        form_frame.grid(row=2, column=1, padx=20, pady=10, sticky="nsew")
        form_frame.grid_columnconfigure(1, weight=1)
        
        # Título del formulario
        ctk.CTkLabel(
            form_frame,
            text="📝 Detalles del Producto",
            font=ctk.CTkFont(size=18, weight="bold")
        ).grid(row=0, column=0, columnspan=2, padx=10, pady=10)
        
        # Campos del formulario
        campos = [
            ("Nombre:", "nombre_entry", 1),
            ("Precio:", "precio_entry", 2),
            ("Stock:", "stock_entry", 3),
            ("Código:", "codigo_entry", 4),
            ("Categoría:", "categoria_entry", 5),
        ]
        
        for i, (label_text, attr_name, row) in enumerate(campos):
            ctk.CTkLabel(form_frame, text=label_text).grid(
                row=row, column=0, padx=10, pady=5, sticky="w")
            
            entry = ctk.CTkEntry(form_frame, width=200)
            entry.grid(row=row, column=1, padx=10, pady=5, sticky="ew")
            setattr(self, attr_name, entry)
        
        # Descripción
        ctk.CTkLabel(form_frame, text="Descripción:").grid(
            row=6, column=0, padx=10, pady=5, sticky="nw")
        
        self.descripcion_text = ctk.CTkTextbox(form_frame, width=200, height=100)
        self.descripcion_text.grid(row=6, column=1, padx=10, pady=5, sticky="ew")
        
        # Botones de acción
        button_frame = ctk.CTkFrame(form_frame)
        button_frame.grid(row=7, column=0, columnspan=2, padx=10, pady=20)
        
        self.save_button = ctk.CTkButton(
            button_frame,
            text="💾 Guardar",
            command=self.guardar_producto,
            width=100
        )
        self.save_button.grid(row=0, column=0, padx=5)
        
        self.clear_button = ctk.CTkButton(
            button_frame,
            text="🗑️ Limpiar",
            command=self.limpiar_formulario,
            width=100
        )
        self.clear_button.grid(row=0, column=1, padx=5)
        
        self.delete_button = ctk.CTkButton(
            button_frame,
            text="🗑️ Eliminar",
            command=self.eliminar_producto,
            width=100,
            fg_color="red",
            hover_color="darkred"
        )
        self.delete_button.grid(row=0, column=2, padx=5)
    
    def setup_estadisticas(self):
        """Configurar panel de estadísticas"""
        stats_frame = ctk.CTkFrame(self)
        stats_frame.grid(row=3, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        
        ctk.CTkLabel(
            stats_frame,
            text="📊 Estadísticas del Sistema",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=10)
        
        self.stats_text = ctk.CTkTextbox(stats_frame, height=120)
        self.stats_text.pack(padx=10, pady=(0, 10), fill="both", expand=True)
        
        # Actualizar estadísticas iniciales
        self.actualizar_estadisticas_completas()
    
    def cargar_productos(self):
        """Cargar productos en el treeview"""
        # Limpiar treeview
        for item in self.productos_tree.get_children():
            self.productos_tree.delete(item)
        
        try:
            # Cargar TODOS los productos usando el inventario manager
            productos, total = self.inventario_manager.buscar_productos(
                termino="",
                solo_activos=True,
                page=1,
                per_page=1000  # Cargar hasta 1000 productos
            )
            
            for producto in productos:
                self.productos_tree.insert("", "end", values=(
                    producto.id[:8] + "...",
                    producto.nombre,
                    f"${producto.precio:.2f}",
                    str(producto.stock),
                    producto.categoria or "Sin categoría",
                    producto.codigo_barras or "N/A"
                ), iid=producto.id)  # Usar ID completo como iid para búsqueda
        
        except Exception as e:
            self.logger.error(f"Error cargando productos: {e}")
    
    def on_barcode_event(self, event_type: str, data: Dict):
        """Manejar eventos de escaneo de códigos"""
        try:
            if event_type == "product_found":
                producto = data['producto']
                self.logger.info(f"Producto escaneado: {producto['nombre']}")
                self.mostrar_producto_formulario(producto)
                # Resaltar en el treeview
                self.resaltar_producto_en_lista(producto['id'])
                
            elif event_type == "product_not_found":
                self.logger.warning(f"Código no encontrado: {data['barcode']}")
                self.mostrar_mensaje_codigo_no_encontrado(data['barcode'])
                
            elif event_type == "product_added":
                self.logger.info(f"Producto agregado desde código: {data['producto']['nombre']}")
                self.cargar_productos()
                self.actualizar_estadisticas_completas()
                
        except Exception as e:
            self.logger.error(f"Error manejando evento de código: {e}")
    
    def open_barcode_scanner(self):
        """Abrir el diálogo de escaneo"""
        try:
            # Asegurar que la ventana esté completamente inicializada
            self.update_idletasks()
            
            def on_product_scanned(producto):
                self.mostrar_producto_formulario(producto)
            
            dialog = BarcodeScanDialog(self, on_product_scanned)
            self.wait_window(dialog)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error abriendo escáner: {str(e)}")
    
    def nuevo_producto_manual(self):
        """Crear un nuevo producto manualmente"""
        try:
            # Limpiar formulario
            self.limpiar_formulario()
            
            # Marcar que estamos en modo creación
            self.producto_seleccionado = None
            
            # Enfocar el campo de nombre
            self.nombre_entry.focus()
            
            self.logger.info("Modo de creación de producto manual activado")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error iniciando creación manual: {str(e)}")
    
    def on_manual_scan(self, event=None):
        """Procesar escaneo manual"""
        try:
            barcode = self.manual_entry.get().strip()
            if not barcode:
                return
            
            producto = self.barcode_service.scan_product_by_barcode(barcode)
            if producto:
                self.mostrar_producto_formulario(producto)
                self.manual_entry.delete(0, 'end')
            else:
                self.mostrar_mensaje_codigo_no_encontrado(barcode)
                
        except Exception as e:
            messagebox.showerror("Error", f"Error en escaneo manual: {str(e)}")
    
    def mostrar_producto_formulario(self, producto):
        """Mostrar detalles del producto en el formulario"""
        try:
            self.producto_seleccionado = producto
            
            # Cargar datos en el formulario
            self.nombre_entry.delete(0, 'end')
            self.nombre_entry.insert(0, producto['nombre'])
            
            self.precio_entry.delete(0, 'end')
            self.precio_entry.insert(0, str(producto['precio']))
            
            self.stock_entry.delete(0, 'end')
            self.stock_entry.insert(0, str(producto['stock']))
            
            self.codigo_entry.delete(0, 'end')
            self.codigo_entry.insert(0, producto.get('codigo_barras', ''))
            
            self.categoria_entry.delete(0, 'end')
            self.categoria_entry.insert(0, producto.get('categoria', ''))
            
            self.descripcion_text.delete('1.0', 'end')
            self.descripcion_text.insert('1.0', producto.get('descripcion', ''))
            
            # Resaltar producto en la lista
            self.resaltar_producto_en_lista(producto['id'])
            
        except Exception as e:
            messagebox.showerror("Error", f"Error mostrando formulario: {str(e)}")
    
    def resaltar_producto_en_lista(self, producto_id: str):
        """Resaltar un producto en el treeview"""
        try:
            for item in self.productos_tree.get_children():
                values = self.productos_tree.item(item)['values']
                if producto_id.startswith(values[0]):
                    self.productos_tree.selection_set(item)
                    self.productos_tree.see(item)
                    break
        except Exception as e:
            self.logger.error(f"Error resaltando producto: {e}")
    
    def guardar_producto(self):
        """Guardar cambios del producto"""
        try:
            # Obtener datos del formulario
            datos = {
                'nombre': self.nombre_entry.get().strip(),
                'precio': float(self.precio_entry.get()),
                'stock': int(self.stock_entry.get()),
                'codigo_barras': self.codigo_entry.get().strip(),
                'categoria': self.categoria_entry.get().strip(),
                'descripcion': self.descripcion_text.get('1.0', 'end-1c').strip()
            }
            
            # Validaciones básicas
            if not datos['nombre']:
                messagebox.showerror("Error", "El nombre es requerido")
                return
            
            if datos['precio'] <= 0:
                messagebox.showerror("Error", "El precio debe ser mayor a 0")
                return
            
            if datos['stock'] < 0:
                messagebox.showerror("Error", "El stock no puede ser negativo")
                return
            
            # Verificar si es un producto nuevo o una edición
            if not self.producto_seleccionado:
                # NUEVO PRODUCTO - Crear manualmente
                self.logger.info("Creando nuevo producto manualmente")
                
                # Verificar que no exista el código de barras si se proporcionó
                if datos['codigo_barras']:
                    existente = self.barcode_service.scan_product_by_barcode(datos['codigo_barras'])
                    if existente:
                        messagebox.showerror("Error", f"Ya existe un producto con el código: {datos['codigo_barras']}")
                        return
                
                # Agregar nuevo producto usando inventario_manager
                nuevo_producto = self.inventario_manager.agregar_producto(
                    nombre=datos['nombre'],
                    precio=datos['precio'],
                    stock=datos['stock'],
                    codigo_barras=datos['codigo_barras'],
                    descripcion=datos['descripcion'],
                    categoria=datos['categoria']
                )
                
                if nuevo_producto:
                    messagebox.showinfo("Éxito", "Producto creado exitosamente")
                    self.logger.info(f"Producto creado: {nuevo_producto.nombre}")
                else:
                    messagebox.showerror("Error", "No se pudo crear el producto")
                    return
                    
            else:
                # EDITAR PRODUCTO EXISTENTE
                self.logger.info(f"Actualizando producto: {self.producto_seleccionado['id']}")
                
                # Verificar código de barras si cambió
                if datos['codigo_barras'] and datos['codigo_barras'] != self.producto_seleccionado.get('codigo_barras', ''):
                    existente = self.barcode_service.scan_product_by_barcode(datos['codigo_barras'])
                    if existente and existente['id'] != self.producto_seleccionado['id']:
                        messagebox.showerror("Error", f"Ya existe otro producto con el código: {datos['codigo_barras']}")
                        return
                
                # Actualizar producto
                actualizado = self.inventario_manager.actualizar_producto(
                    producto_id=self.producto_seleccionado['id'],
                    nombre=datos['nombre'],
                    precio=datos['precio'],
                    stock=datos['stock'],
                    codigo_barras=datos['codigo_barras'],
                    descripcion=datos['descripcion'],
                    categoria=datos['categoria']
                )
                
                if actualizado:
                    messagebox.showinfo("Éxito", "Producto actualizado exitosamente")
                    self.logger.info(f"Producto actualizado: {datos['nombre']}")
                else:
                    messagebox.showerror("Error", "No se pudo actualizar el producto")
                    return
            
            # Limpiar y recargar
            self.limpiar_formulario()
            self.cargar_productos()
            self.actualizar_estadisticas_completas()
            
        except ValueError as e:
            messagebox.showerror("Error", f"Por favor ingrese valores válidos: {str(e)}")
        except Exception as e:
            self.logger.error(f"Error guardando producto: {e}")
            messagebox.showerror("Error", f"Error guardando producto: {str(e)}")
    
    def limpiar_formulario(self):
        """Limpiar el formulario"""
        self.producto_seleccionado = None
        
        self.nombre_entry.delete(0, 'end')
        self.precio_entry.delete(0, 'end')
        self.stock_entry.delete(0, 'end')
        self.codigo_entry.delete(0, 'end')
        self.categoria_entry.delete(0, 'end')
        self.descripcion_text.delete('1.0', 'end')
        
        # Limpiar selección
        self.productos_tree.selection_remove(self.productos_tree.selection())
    
    def eliminar_producto(self):
        """Eliminar producto seleccionado"""
        try:
            if not self.producto_seleccionado or self.producto_seleccionado['id'].startswith('dummy'):
                messagebox.showwarning("Advertencia", "Seleccione un producto válido para eliminar")
                return
            
            if messagebox.askyesno(
                "Confirmar Eliminación",
                f"¿Está seguro de eliminar '{self.producto_seleccionado['nombre']}'?"
            ):
                if self.inventario_manager.eliminar_producto(self.producto_seleccionado['id']):
                    messagebox.showinfo("Éxito", "Producto eliminado exitosamente")
                    self.limpiar_formulario()
                    self.cargar_productos()
                    self.actualizar_estadisticas_completas()
                else:
                    messagebox.showerror("Error", "No se pudo eliminar el producto")
                    
        except Exception as e:
            messagebox.showerror("Error", f"Error eliminando producto: {str(e)}")
    
    def on_producto_seleccionado(self, event):
        """Manejar selección de producto"""
        try:
            seleccion = self.productos_tree.selection()
            if seleccion:
                item = seleccion[0]
                producto_id = item  # El iid es el ID completo del producto
                
                # Obtener producto completo del inventario
                producto_obj = self.inventario_manager.obtener_producto(producto_id)
                if producto_obj:
                    # Convertir a diccionario para mostrar en formulario
                    producto_dict = {
                        'id': producto_obj.id,
                        'nombre': producto_obj.nombre,
                        'precio': producto_obj.precio,
                        'stock': producto_obj.stock,
                        'codigo_barras': producto_obj.codigo_barras or '',
                        'categoria': producto_obj.categoria or '',
                        'descripcion': producto_obj.descripcion or ''
                    }
                    self.mostrar_producto_formulario(producto_dict)
                    self.logger.info(f"Producto seleccionado: {producto_obj.nombre}")
                
        except Exception as e:
            self.logger.error(f"Error en selección de producto: {e}")
    
    def mostrar_mensaje_codigo_no_encontrado(self, barcode: str):
        """Mostrar mensaje de código no encontrado"""
        messagebox.showinfo(
            "Producto No Encontrado",
            f"No se encontró ningún producto con el código:\n\n{barcode}\n\n"
            "Opciones:\n"
            "• Verifique el código ingresado\n"
            "• Agregue el producto como nuevo\n"
            "• Use el escáner para verificar el código"
        )
    
    def show_configuracion(self):
        """Mostrar configuración del lector de códigos"""
        try:
            stats = self.barcode_service.get_barcode_statistics()
            
            config_text = f"""⚙️ Configuración del Lector de Códigos

📊 Estadísticas Actuales:
• Productos totales: {stats.get('total_products', 0)}
• Con códigos: {stats.get('products_with_barcodes', 0)}
• Cobertura: {stats.get('barcode_coverage', 0):.1%}

📈 Rendimiento:
• Búsquedas exitosas: {stats.get('successful_lookups', 0)}
• Búsquedas fallidas: {stats.get('failed_lookups', 0)}
• Tasa de éxito: {stats.get('success_rate', 0):.1%}

📊 Actividad:
• Productos agregados: {stats.get('products_added', 0)}
• Stocks actualizados: {stats.get('products_updated', 0)}
• Tiempo de sesión: {stats.get('session_duration_minutes', 0):.1f} min

🎯 Uso:
• F12: Abrir escáner de códigos
• Enter: Buscar código manual
• Doble click: Editar producto
• Escanear: Agregar al carrito (desde ventas)

💡 Hardware:
• Estado escáner: {'Activo' if self.barcode_service.barcode_service._running else 'Inactivo'}
• Cámara conectada: {'Sí' if hasattr(self.barcode_service.barcode_service, '_camera') and self.barcode_service.barcode_service._camera and self.barcode_service.barcode_service._camera.isOpened() else 'No'}"""
            
            # Mostrar en un diálogo
            dialog = ctk.CTkToplevel(self)
            dialog.title("Configuración del Lector")
            dialog.geometry("500x600")
            dialog.transient(self)
            
            # Text widget con scroll
            text_widget = ctk.CTkTextbox(dialog, wrap="word")
            text_widget.pack(padx=20, pady=20, fill="both", expand=True)
            text_widget.insert("1.0", config_text)
            
            # Botón de cerrar
            ctk.CTkButton(
                dialog,
                text="Cerrar",
                command=dialog.destroy,
                width=100
            ).pack(pady=20)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error mostrando configuración: {str(e)}")
    
    def actualizar_estadisticas_periodicamente(self):
        """Actualizar estadísticas en intervalos"""
        try:
            self.actualizar_estadisticas_completas()
            
            # Programar siguiente actualización (cada 5 segundos)
            self.after(5000, self.actualizar_estadisticas_periodicamente)
            
        except Exception as e:
            self.logger.error(f"Error actualizando estadísticas: {e}")
    
    def actualizar_estadisticas_completas(self):
        """Actualizar el panel de estadísticas"""
        try:
            stats = self.barcode_service.get_barcode_statistics()
            
            stats_text = f"""📊 ESTADÍSTICAS DEL SISTEMA DE CÓDIGOS

📈 ESTADÍSTICAS GENERALES:
• Productos totales: {stats.get('total_products', 0)}
• Productos con códigos: {stats.get('products_with_barcodes', 0)}
• Cobertura de códigos: {stats.get('barcode_coverage', 0):.1%}

🎯 RENDIMIENTO DE ESCANEO:
• Búsquedas exitosas: {stats.get('successful_lookups', 0)}
• Búsquedas fallidas: {stats.get('failed_lookups', 0)}
• Tasa de éxito: {stats.get('success_rate', 0):.1%}
• Tasa de error: {stats.get('failure_rate', 0):.1%}

📊 OPERACIONES RECIENTES:
• Productos agregados: {stats.get('products_added', 0)}
• Stocks actualizados: {stats.get('products_updated', 0)}
• Tiempo de sesión: {stats.get('session_duration_minutes', 0):.1f} minutos

📋 FORMATOS DETECTADOS:"""
            
            # Agregar formato específicos si están disponibles
            formatos = stats.get('formats_detected', {})
            if formatos:
                for formato, cantidad in formatos.items():
                    stats_text += f"\n• {formato}: {cantidad}"
            
            self.stats_text.delete("1.0", "end")
            self.stats_text.insert("1.0", stats_text)
            
        except Exception as e:
            self.logger.error(f"Error actualizando estadísticas: {e}")
            self.stats_text.delete("1.0", "end")
            self.stats_text.insert("1.0", "Error cargando estadísticas")