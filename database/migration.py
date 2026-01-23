import json
import os
from typing import Dict, List, Optional
from datetime import date, datetime
import uuid
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database import SessionLocal, Producto, Venta, DetalleVenta, Usuario, ConfiguracionImpuestos
from pos_system.models.entities import Producto as OldProducto, Venta as OldVenta, DetalleVenta as OldDetalleVenta

class MigrationManager:
    def __init__(self):
        self.data_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'data')
        self.db = SessionLocal()
    
    def migrate_all_data(self):
        """Migrar todos los datos de JSON a SQLite"""
        try:
            print("Iniciando migración de datos a SQLite...")
            
            # 1. Migrar productos
            self.migrate_productos()
            
            # 2. Migrar ventas
            self.migrate_ventas()
            
            # 3. Crear configuración inicial
            self.create_initial_config()
            
            # 4. Crear usuario admin por defecto (si no existe)
            self.create_default_admin()
            
            print("Migración a SQLite completada exitosamente!")
            return True
            
        except Exception as e:
            print(f"Error durante migración: {str(e)}")
            return False
        finally:
            self.db.close()
    
    def migrate_productos(self):
        """Migrar productos desde JSON"""
        productos_file = os.path.join(self.data_dir, 'productos.json')
        
        if not os.path.exists(productos_file):
            print("Archivo de productos no encontrado. Creando productos de prueba...")
            self.create_test_productos()
            return
        
        try:
            with open(productos_file, 'r', encoding='utf-8') as f:
                productos_data = json.load(f)
            
            print(f"Migrando {len(productos_data)} productos...")
            
            for producto_data in productos_data:
                old_producto = OldProducto.from_dict(producto_data)
                
                # Verificar si producto ya existe
                existing = self.db.query(Producto).filter(Producto.id == old_producto.id).first()
                if existing:
                    continue
                
                # Crear nuevo producto
                new_producto = Producto(
                    id=old_producto.id,
                    nombre=old_producto.nombre,
                    precio=old_producto.precio,
                    stock=old_producto.stock,
                    codigo_barras=old_producto.codigo_barras or None,
                    descripcion=old_producto.descripcion or None,
                    categoria=old_producto.categoria or "Sin categoría",
                    precio_con_iva=True,
                    activo=True
                )
                
                self.db.add(new_producto)
            
            self.db.commit()
            print(f"Se migraron {len(productos_data)} productos exitosamente")
            
        except Exception as e:
            print(f"Error migrando productos: {str(e)}")
            self.db.rollback()
    
    def migrate_ventas(self):
        """Migrar ventas desde JSON"""
        ventas_file = os.path.join(self.data_dir, 'ventas.json')
        
        if not os.path.exists(ventas_file):
            print("Archivo de ventas no encontrado. Omitiendo migración de ventas.")
            return
        
        try:
            with open(ventas_file, 'r', encoding='utf-8') as f:
                ventas_data = json.load(f)
            
            # Primero necesitamos todos los productos para referencias
            productos_dict = {p.id: p for p in self.db.query(Producto).all()}
            
            print(f"Migrando {len(ventas_data)} ventas...")
            
            for venta_data in ventas_data:
                # Convertir fecha string a datetime
                fecha = datetime.fromisoformat(venta_data['fecha'])
                
                # Crear nueva venta
                new_venta = Venta(
                    id=venta_data['id'],
                    usuario_cajero_id=None,  # Asignar al admin por defecto después
                    cliente="Cliente general",
                    subtotal=venta_data['subtotal'],
                    iva_porcentaje=15.0,  # Actualizado a 15%
                    iva_monto=venta_data['iva'],
                    descuento=0,
                    total=venta_data['total'],
                    forma_pago="efectivo",
                    estado="completada",
                    fecha=fecha
                )
                
                self.db.add(new_venta)
                self.db.flush()  # Para obtener el ID de la venta
                
                # Migrar detalles de venta
                for detalle_data in venta_data['detalles']:
                    producto_id = detalle_data['producto_id']
                    
                    # Verificar que el producto existe
                    if producto_id not in productos_dict:
                        continue
                    
                    new_detalle = DetalleVenta(
                        venta_id=new_venta.id,
                        producto_id=producto_id,
                        cantidad=detalle_data['cantidad'],
                        precio_unitario=detalle_data['precio_unitario'],
                        descuento_porcentaje=detalle_data.get('descuento', 0),
                        subtotal=detalle_data['subtotal']
                    )
                    
                    self.db.add(new_detalle)
            
            self.db.commit()
            print(f"Se migraron {len(ventas_data)} ventas exitosamente")
            
        except Exception as e:
            print(f"Error migrando ventas: {str(e)}")
            self.db.rollback()
    
    def create_test_productos(self):
        """Crear productos de prueba"""
        productos_prueba = [
            {"nombre": "Refresco Cola", "precio": 15.00, "stock": 100, "categoria": "Bebidas"},
            {"nombre": "Papitas", "precio": 10.00, "stock": 50, "categoria": "Snacks"},
            {"nombre": "Chocolates", "precio": 20.00, "stock": 30, "categoria": "Dulces"},
            {"nombre": "Agua Purificada", "precio": 8.00, "stock": 200, "categoria": "Bebidas"},
            {"nombre": "Pan Dulce", "precio": 12.00, "stock": 40, "categoria": "Panadería"},
            {"nombre": "Leche", "precio": 25.00, "stock": 60, "categoria": "Lácteos"},
            {"nombre": "Huevos", "precio": 35.00, "stock": 25, "categoria": "Lácteos"},
            {"nombre": "Cereal", "precio": 45.00, "stock": 20, "categoria": "Desayuno"},
            {"nombre": "Café", "precio": 60.00, "stock": 15, "categoria": "Bebidas"},
            {"nombre": "Galletas", "precio": 18.00, "stock": 80, "categoria": "Snacks"}
        ]
        
        print("Creando productos de prueba...")
        
        for producto_data in productos_prueba:
            producto = Producto(
                nombre=producto_data["nombre"],
                precio=producto_data["precio"],
                stock=producto_data["stock"],
                categoria=producto_data["categoria"],
                precio_con_iva=True,
                activo=True
            )
            self.db.add(producto)
        
        self.db.commit()
        print(f"Se crearon {len(productos_prueba)} productos de prueba")
    
    def create_initial_config(self):
        """Crear configuración inicial de impuestos"""
        # Verificar si ya existe configuración
        existing = self.db.query(ConfiguracionImpuestos).first()
        if existing:
            return
        
        config_iva = ConfiguracionImpuestos(
            nombre="IVA",
            porcentaje=15.0,
            activo=True
        )
        
        self.db.add(config_iva)
        self.db.commit()
        print("Configuración inicial de impuestos creada")
    
    def create_default_admin(self):
        """Crear usuario administrador por defecto"""
        # Verificar si ya existe un usuario admin
        existing_admin = self.db.query(Usuario).filter(Usuario.rol == 'admin').first()
        if existing_admin:
            return
        
        from pos_system.services.auth import auth_manager
        
        if auth_manager.create_user(
            username="admin",
            password="admin123",  # Contraseña por defecto - debe cambiarse
            email="admin@pos.local",
            rol="admin",
            nombre_completo="Administrador del Sistema"
        ):
            print("Usuario administrador por defecto creado (admin/admin123)")
            print("IMPORTANTE: Cambie esta contraseña en el primer inicio de sesión")
    
    def backup_json_data(self):
        """Crear backup de datos JSON antes de migrar"""
        backup_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'backup', 'json_data')
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        for filename in ['productos.json', 'ventas.json']:
            src = os.path.join(self.data_dir, filename)
            if os.path.exists(src):
                dst = os.path.join(backup_dir, f"{timestamp}_{filename}")
                import shutil
                shutil.copy2(src, dst)
                print(f"Backup creado: {dst}")

def run_migration():
    """Ejecutar migración completa"""
    migrator = MigrationManager()
    
    print("=== Sistema de Migración POS (SQLite) ===")
    print("Migrando datos desde JSON a SQLite...")
    
    # Crear backup de seguridad
    migrator.backup_json_data()
    
    # Crear tablas
    from config.database import create_tables
    create_tables()
    
    # Ejecutar migración
    success = migrator.migrate_all_data()
    
    if success:
        print("\n✅ Migración a SQLite completada exitosamente!")
        print("📋 Resumen:")
        print("   - Productos migrados")
        print("   - Ventas migradas") 
        print("   - Configuración inicial creada")
        print("   - Usuario admin creado (admin/admin123)")
        print("   - Base de datos SQLite: pos_system.db")
        print("\n⚠️  Importante: Cambie la contraseña del administrador")
    else:
        print("\n❌ Error durante la migración. Revise los logs.")

if __name__ == "__main__":
    run_migration()