"""
Script de migración de JSON a SQLAlchemy
Transfiere datos de productos.json y ventas.json a la base de datos SQLite
"""
import json
import os
from datetime import datetime
from typing import List, Dict

from config.database import SessionLocal, Producto, Venta, DetalleVenta
from pos_system.logging_config import get_logger


class DataMigrator:
    """Migrador de datos desde JSON a SQLAlchemy"""
    
    def __init__(self):
        self.logger = get_logger('migrator')
        self.data_dir = os.path.join(os.path.dirname(__file__), 'data')
        
    def migrar_productos(self) -> int:
        """Migrar productos desde productos.json a SQLite"""
        productos_file = os.path.join(self.data_dir, 'productos.json')
        
        if not os.path.exists(productos_file):
            self.logger.warning("Archivo productos.json no encontrado, omitiendo migración de productos")
            return 0
        
        try:
            with open(productos_file, 'r', encoding='utf-8') as f:
                productos_data = json.load(f)
            
            db = SessionLocal()
            migrados = 0
            
            try:
                for producto_data in productos_data:
                    # Verificar si ya existe
                    existente = db.query(Producto).filter(Producto.id == producto_data['id']).first()
                    if existente:
                        self.logger.debug(f"Producto ya existe, omitiendo: {producto_data['nombre']}")
                        continue
                    
                    # Crear producto SQLAlchemy
                    producto_sql = Producto(
                        id=producto_data['id'],
                        nombre=producto_data['nombre'],
                        precio=float(producto_data['precio']),
                        stock=int(producto_data['stock']),
                        codigo_barras=producto_data.get('codigo_barras', ''),
                        descripcion=producto_data.get('descripcion', ''),
                        categoria=producto_data.get('categoria', ''),
                        activo=True,
                        fecha_creacion=datetime.fromisoformat(producto_data['fecha_creacion']),
                        fecha_actualizacion=datetime.fromisoformat(producto_data['fecha_actualizacion'])
                    )
                    
                    db.add(producto_sql)
                    migrados += 1
                
                db.commit()
                self.logger.info(f"Productos migrados exitosamente: {migrados}")
                return migrados
                
            except Exception as e:
                db.rollback()
                self.logger.error(f"Error migrando productos: {e}")
                raise
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"Error leyendo archivo productos.json: {e}")
            raise
    
    def migrar_ventas(self) -> int:
        """Migrar ventas desde ventas.json a SQLite"""
        ventas_file = os.path.join(self.data_dir, 'ventas.json')
        
        if not os.path.exists(ventas_file):
            self.logger.warning("Archivo ventas.json no encontrado, omitiendo migración de ventas")
            return 0
        
        try:
            with open(ventas_file, 'r', encoding='utf-8') as f:
                ventas_data = json.load(f)
            
            db = SessionLocal()
            migrados = 0
            
            try:
                for venta_data in ventas_data:
                    # Verificar si ya existe
                    existente = db.query(Venta).filter(Venta.id == venta_data['id']).first()
                    if existente:
                        self.logger.debug(f"Venta ya existe, omitiendo: {venta_data['id']}")
                        continue
                    
                    # Crear venta SQLAlchemy
                    venta_sql = Venta(
                        id=venta_data['id'],
                        cliente=venta_data.get('cliente', 'Cliente general'),
                        subtotal=float(venta_data['subtotal']),
                        iva_porcentaje=15.0,
                        iva_monto=float(venta_data['iva']),
                        descuento=float(venta_data.get('descuento', 0)),
                        total=float(venta_data['total']),
                        forma_pago=venta_data.get('forma_pago', 'efectivo'),
                        estado='completada',
                        fecha=datetime.fromisoformat(venta_data['fecha'])
                    )
                    
                    db.add(venta_sql)
                    db.flush()  # Para obtener el ID
                    
                    # Migrar detalles
                    for detalle_data in venta_data['detalles']:
                        detalle_sql = DetalleVenta(
                            venta_id=venta_sql.id,
                            producto_id=detalle_data['producto_id'],
                            cantidad=int(detalle_data['cantidad']),
                            precio_unitario=float(detalle_data['precio_unitario']),
                            descuento_porcentaje=float(detalle_data.get('descuento', 0)),
                            subtotal=float(detalle_data['subtotal'])
                        )
                        db.add(detalle_sql)
                    
                    migrados += 1
                
                db.commit()
                self.logger.info(f"Ventas migradas exitosamente: {migrados}")
                return migrados
                
            except Exception as e:
                db.rollback()
                self.logger.error(f"Error migrando ventas: {e}")
                raise
            finally:
                db.close()
                
        except Exception as e:
            self.logger.error(f"Error leyendo archivo ventas.json: {e}")
            raise
    
    def crear_backup_json(self):
        """Crear backup de archivos JSON antes de migrar"""
        import shutil
        from datetime import datetime
        
        backup_dir = os.path.join(os.path.dirname(__file__), 'backups', 'migration_backup')
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        archivos_json = ['productos.json', 'ventas.json']
        for archivo in archivos_json:
            origen = os.path.join(self.data_dir, archivo)
            if os.path.exists(origen):
                destino = os.path.join(backup_dir, f"{timestamp}_{archivo}")
                shutil.copy2(origen, destino)
                self.logger.info(f"Backup creado: {destino}")
    
    def migrar_todo(self) -> Dict[str, int]:
        """Ejecutar migración completa"""
        self.logger.info("Iniciando migración de datos JSON a SQLAlchemy")
        
        # Crear backup antes de migrar
        self.crear_backup_json()
        
        resultados = {}
        
        # Migrar productos
        productos_migrados = self.migrar_productos()
        resultados['productos'] = productos_migrados
        
        # Migrar ventas
        ventas_migradas = self.migrar_ventas()
        resultados['ventas'] = ventas_migradas
        
        total_migrado = productos_migrados + ventas_migradas
        self.logger.info(f"Migración completada. Total registros migrados: {total_migrado}")
        
        return resultados
    
    def verificar_migracion(self) -> Dict:
        """Verificar estado de la migración"""
        db = SessionLocal()
        try:
            # Contar registros en SQLite
            productos_sql = db.query(Producto).count()
            ventas_sql = db.query(Venta).count()
            detalles_sql = db.query(DetalleVenta).count()
            
            # Contar registros en JSON si existen
            productos_json = 0
            ventas_json = 0
            
            productos_file = os.path.join(self.data_dir, 'productos.json')
            if os.path.exists(productos_file):
                with open(productos_file, 'r', encoding='utf-8') as f:
                    productos_json = len(json.load(f))
            
            ventas_file = os.path.join(self.data_dir, 'ventas.json')
            if os.path.exists(ventas_file):
                with open(ventas_file, 'r', encoding='utf-8') as f:
                    ventas_json = len(json.load(f))
            
            estado = {
                'sqlite': {
                    'productos': productos_sql,
                    'ventas': ventas_sql,
                    'detalles_venta': detalles_sql
                },
                'json': {
                    'productos': productos_json,
                    'ventas': ventas_json
                },
                'migration_status': {
                    'productos_migrated': productos_sql >= productos_json,
                    'ventas_migrated': ventas_sql >= ventas_json,
                    'complete_migration': productos_sql >= productos_json and ventas_sql >= ventas_json
                }
            }
            
            self.logger.info(f"Estado de migración: {estado}")
            return estado
            
        finally:
            db.close()


def main():
    """Función principal para ejecutar migración"""
    migrator = DataMigrator()
    
    print("🔄 Sistema de Migración JSON → SQLAlchemy")
    print("=" * 50)
    
    # Verificar estado actual
    print("📊 Verificando estado actual...")
    estado = migrator.verificar_migracion()
    print(f"Productos (JSON/SQLite): {estado['json']['productos']}/{estado['sqlite']['productos']}")
    print(f"Ventas (JSON/SQLite): {estado['json']['ventas']}/{estado['sqlite']['ventas']}")
    
    if estado['migration_status']['complete_migration']:
        print("\n✅ La migración ya está completa. No se requiere acción.")
        return
    
    # Preguntar si desea continuar
    respuesta = input("\n❓ ¿Desea continuar con la migración? (s/N): ").lower().strip()
    if respuesta != 's':
        print("❌ Migración cancelada.")
        return
    
    # Ejecutar migración
    print("\n🚀 Iniciando migración...")
    try:
        resultados = migrator.migrar_todo()
        print(f"\n✅ Migración completada exitosamente:")
        print(f"   📦 Productos migrados: {resultados['productos']}")
        print(f"   💰 Ventas migradas: {resultados['ventas']}")
        
        # Verificación final
        print("\n📊 Verificación post-migración:")
        estado_final = migrator.verificar_migracion()
        print(f"Productos (SQLite): {estado_final['sqlite']['productos']}")
        print(f"Ventas (SQLite): {estado_final['sqlite']['ventas']}")
        
        if estado_final['migration_status']['complete_migration']:
            print("\n🎉 ¡Migración completa y exitosa!")
        else:
            print("\n⚠️ La migración completó pero hay inconsistencias.")
            
    except Exception as e:
        print(f"\n❌ Error durante la migración: {e}")
        print("Por favor revise los logs para más detalles.")


if __name__ == "__main__":
    main()