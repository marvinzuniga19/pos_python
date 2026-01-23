"""
Servicio unificado de Inventario usando SQLAlchemy
Reemplaza el servicio basado en JSON para consistencia total
"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc, func

from config.database import SessionLocal, Producto
from pos_system.exceptions import (
    ProductoNoEncontradoError, 
    StockInsuficienteError, 
    DatabaseError,
    ValidationError
)
from pos_system.logging_config import get_logger
from pos_system.config import get_config


class InventarioManager:
    """Gestor unificado de inventario con SQLAlchemy"""
    
    def __init__(self):
        self.logger = get_logger('inventario')
        self.config = get_config()
    
    def _get_db(self) -> Session:
        """Obtener sesión de base de datos con manejo de errores"""
        try:
            return SessionLocal()
        except Exception as e:
            self.logger.error(f"Error conectando a base de datos: {e}")
            raise DatabaseError(f"No se puede conectar a la base de datos: {e}")
    
    def agregar_producto(self, nombre: str, precio: float, stock: int, 
                        codigo_barras: str = "", descripcion: str = "", 
                        categoria: str = "", creado_por: Optional[int] = None) -> Producto:
        """Agregar un nuevo producto al inventario"""
        if not nombre or not nombre.strip():
            raise ValidationError("El nombre del producto es requerido")
        
        if precio <= 0:
            raise ValidationError("El precio debe ser mayor a 0")
        
        if stock < 0:
            raise ValidationError("El stock no puede ser negativo")
        
        db = self._get_db()
        try:
            # Verificar si ya existe el código de barras
            if codigo_barras:
                existente = db.query(Producto).filter(
                    Producto.codigo_barras == codigo_barras
                ).first()
                if existente:
                    raise ValidationError(f"Ya existe un producto con el código de barras: {codigo_barras}")
            
            producto = Producto(
                nombre=nombre.strip(),
                precio=float(precio),
                stock=int(stock),
                codigo_barras=codigo_barras.strip() if codigo_barras else None,
                descripcion=descripcion.strip() if descripcion else None,
                categoria=categoria.strip() if categoria else None,
                creado_por=creado_por
            )
            
            db.add(producto)
            db.commit()
            db.refresh(producto)
            
            self.logger.info(f"Producto agregado: {producto.nombre} (ID: {producto.id})")
            return producto
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"Error agregando producto: {e}")
            if isinstance(e, (ValidationError, DatabaseError)):
                raise
            raise DatabaseError(f"Error al agregar producto: {e}")
        finally:
            db.close()
    
    def obtener_producto(self, producto_id: str) -> Optional[Producto]:
        """Obtener un producto por su ID"""
        db = self._get_db()
        try:
            producto = db.query(Producto).filter(Producto.id == producto_id).first()
            if not producto:
                self.logger.warning(f"Producto no encontrado: {producto_id}")
                return None
            
            self.logger.debug(f"Producto obtenido: {producto.nombre}")
            return producto
            
        except Exception as e:
            self.logger.error(f"Error obteniendo producto {producto_id}: {e}")
            raise DatabaseError(f"Error al obtener producto: {e}")
        finally:
            db.close()
    
    def obtener_producto_por_codigo_barras(self, codigo_barras: str) -> Optional[Producto]:
        """Obtener un producto por código de barras"""
        if not codigo_barras:
            return None
        
        db = self._get_db()
        try:
            producto = db.query(Producto).filter(
                Producto.codigo_barras == codigo_barras.strip()
            ).first()
            
            if producto:
                self.logger.debug(f"Producto encontrado por código: {producto.nombre}")
            else:
                self.logger.debug(f"Código de barras no encontrado: {codigo_barras}")
                
            return producto
            
        except Exception as e:
            self.logger.error(f"Error buscando por código de barras {codigo_barras}: {e}")
            raise DatabaseError(f"Error al buscar producto: {e}")
        finally:
            db.close()
    
    def buscar_productos(self, termino: str = "", categoria: str = "", 
                        solo_activos: bool = True, page: int = 1, 
                        per_page: int = None) -> Tuple[List[Producto], int]:
        """Buscar productos con paginación"""
        if per_page is None:
            per_page = self.config.get('DEFAULT_PAGE_SIZE', 50)
        
        # Validar límites
        max_per_page = self.config.get('MAX_PAGE_SIZE', 200)
        if per_page > max_per_page:
            per_page = max_per_page
        
        db = self._get_db()
        try:
            query = db.query(Producto)
            
            # Aplicar filtros
            if termino:
                termino = f"%{termino.lower()}%"
                query = query.filter(
                    or_(
                        Producto.nombre.ilike(termino),
                        Producto.descripcion.ilike(termino),
                        Producto.codigo_barras.ilike(termino)
                    )
                )
            
            if categoria:
                query = query.filter(Producto.categoria == categoria)
            
            if solo_activos:
                query = query.filter(Producto.activo == True)
            
            # Contar total para paginación
            total = query.count()
            
            # Aplicar paginación
            offset = (page - 1) * per_page
            productos = query.order_by(Producto.nombre).offset(offset).limit(per_page).all()
            
            self.logger.info(f"Búsqueda productos: {len(productos)} resultados de {total} totales")
            return productos, total
            
        except Exception as e:
            self.logger.error(f"Error buscando productos: {e}")
            raise DatabaseError(f"Error al buscar productos: {e}")
        finally:
            db.close()
    
    def actualizar_producto(self, producto_id: str, **kwargs) -> bool:
        """Actualizar información de un producto"""
        db = self._get_db()
        try:
            producto = db.query(Producto).filter(Producto.id == producto_id).first()
            if not producto:
                raise ProductoNoEncontradoError(f"Producto no encontrado: {producto_id}")
            
            # Validar campos actualizables
            campos_permitidos = {
                'nombre', 'precio', 'stock', 'codigo_barras', 
                'descripcion', 'categoria', 'activo'
            }
            
            for key, value in kwargs.items():
                if key not in campos_permitidos:
                    continue
                
                # Validaciones específicas
                if key == 'nombre' and (not value or not value.strip()):
                    raise ValidationError("El nombre no puede estar vacío")
                elif key == 'precio' and float(value) <= 0:
                    raise ValidationError("El precio debe ser mayor a 0")
                elif key == 'stock' and int(value) < 0:
                    raise ValidationError("El stock no puede ser negativo")
                
                setattr(producto, key, value)
            
            # Actualizar timestamp
            producto.fecha_actualizacion = datetime.utcnow()
            
            db.commit()
            
            self.logger.info(f"Producto actualizado: {producto.nombre} (ID: {producto_id})")
            return True
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"Error actualizando producto {producto_id}: {e}")
            if isinstance(e, (ProductoNoEncontradoError, ValidationError, DatabaseError)):
                raise
            raise DatabaseError(f"Error al actualizar producto: {e}")
        finally:
            db.close()
    
    def eliminar_producto(self, producto_id: str, forzar: bool = False) -> bool:
        """Eliminar o desactivar un producto"""
        db = self._get_db()
        try:
            producto = db.query(Producto).filter(Producto.id == producto_id).first()
            if not producto:
                raise ProductoNoEncontradoError(f"Producto no encontrado: {producto_id}")
            
            if forzar:
                # Eliminación física (peligroso, solo para admin)
                db.delete(producto)
                self.logger.warning(f"Producto eliminado físicamente: {producto.nombre}")
            else:
                # Desactivación lógica (recomendado)
                producto.activo = False
                producto.fecha_actualizacion = datetime.utcnow()
                self.logger.info(f"Producto desactivado: {producto.nombre}")
            
            db.commit()
            return True
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"Error eliminando producto {producto_id}: {e}")
            if isinstance(e, (ProductoNoEncontradoError, DatabaseError)):
                raise
            raise DatabaseError(f"Error al eliminar producto: {e}")
        finally:
            db.close()
    
    def actualizar_stock(self, producto_id: str, cantidad: int) -> bool:
        """Actualizar stock de un producto"""
        if cantidad == 0:
            return True
        
        db = self._get_db()
        try:
            producto = db.query(Producto).filter(
                and_(Producto.id == producto_id, Producto.activo == True)
            ).first()
            
            if not producto:
                raise ProductoNoEncontradoError(f"Producto no encontrado o inactivo: {producto_id}")
            
            nuevo_stock = producto.stock + cantidad
            
            if nuevo_stock < 0:
                raise StockInsuficienteError(
                    f"Stock insuficiente. Actual: {producto.stock}, Intentado: -{abs(cantidad)}"
                )
            
            producto.stock = nuevo_stock
            producto.fecha_actualizacion = datetime.utcnow()
            
            db.commit()
            
            self.logger.info(f"Stock actualizado: {producto.nombre} ({nuevo_stock} unidades)")
            return True
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"Error actualizando stock del producto {producto_id}: {e}")
            if isinstance(e, (ProductoNoEncontradoError, StockInsuficienteError, DatabaseError)):
                raise
            raise DatabaseError(f"Error al actualizar stock: {e}")
        finally:
            db.close()
    
    def obtener_categorias(self) -> List[str]:
        """Obtener lista de categorías únicas"""
        db = self._get_db()
        try:
            categorias = db.query(Producto.categoria).filter(
                and_(Producto.categoria.isnot(None), Producto.categoria != '', Producto.activo == True)
            ).distinct().all()
            
            resultado = [cat[0] for cat in categorias if cat[0]]
            self.logger.debug(f"Categorías encontradas: {len(resultado)}")
            return sorted(resultado)
            
        except Exception as e:
            self.logger.error(f"Error obteniendo categorías: {e}")
            raise DatabaseError(f"Error al obtener categorías: {e}")
        finally:
            db.close()
    
    def obtener_productos_bajo_stock(self, umbral: Optional[int] = None) -> List[Producto]:
        """Obtener productos con stock bajo"""
        if umbral is None:
            umbral = self.config.get('STOCK_WARNING_THRESHOLD', 10)
        
        db = self._get_db()
        try:
            productos = db.query(Producto).filter(
                and_(
                    Producto.stock <= umbral,
                    Producto.activo == True
                )
            ).order_by(Producto.stock.asc()).all()
            
            self.logger.info(f"Productos bajo stock (≤{umbral}): {len(productos)}")
            return productos
            
        except Exception as e:
            self.logger.error(f"Error obteniendo productos bajo stock: {e}")
            raise DatabaseError(f"Error al obtener productos bajo stock: {e}")
        finally:
            db.close()
    
    def obtener_valor_total_inventario(self) -> float:
        """Calcular valor total del inventario"""
        db = self._get_db()
        try:
            resultado = db.query(
                func.sum(Producto.precio * Producto.stock)
            ).filter(Producto.activo == True).scalar()
            
            valor_total = float(resultado or 0)
            self.logger.info(f"Valor total inventario: ${valor_total:,.2f}")
            return valor_total
            
        except Exception as e:
            self.logger.error(f"Error calculando valor inventario: {e}")
            raise DatabaseError(f"Error al calcular valor del inventario: {e}")
        finally:
            db.close()
    
    def generar_reporte_inventario(self) -> Dict:
        """Generar reporte completo de inventario"""
        try:
            productos_activos, total_activos = self.buscar_productos(solo_activos=True)
            categorias = self.obtener_categorias()
            productos_bajo_stock = self.obtener_productos_bajo_stock()
            valor_total = self.obtener_valor_total_inventario()
            
            # Productos por categoría
            productos_por_categoria = {}
            db = self._get_db()
            try:
                for categoria in categorias:
                    productos_cat = db.query(Producto).filter(
                        and_(Producto.categoria == categoria, Producto.activo == True)
                    ).all()
                    
                    productos_por_categoria[categoria] = {
                        'cantidad': len(productos_cat),
                        'valor_total': sum(float(p.precio) * p.stock for p in productos_cat)
                    }
            finally:
                db.close()
            
            reporte = {
                'timestamp': datetime.utcnow().isoformat(),
                'resumen': {
                    'total_productos_activos': total_activos,
                    'total_categorias': len(categorias),
                    'productos_bajo_stock': len(productos_bajo_stock),
                    'valor_total_inventario': valor_total
                },
                'categorias': categorias,
                'productos_por_categoria': productos_por_categoria,
                'alertas_stock': [
                    {
                        'id': p.id,
                        'nombre': p.nombre,
                        'stock_actual': p.stock,
                        'categoria': p.categoria
                    }
                    for p in productos_bajo_stock
                ]
            }
            
            self.logger.info(f"Reporte de inventario generado: {reporte['resumen']}")
            return reporte
            
        except Exception as e:
            self.logger.error(f"Error generando reporte inventario: {e}")
            raise DatabaseError(f"Error al generar reporte de inventario: {e}")


# Instancia global del servicio (mantiene compatibilidad con código existente)
inventario_manager = InventarioManager()