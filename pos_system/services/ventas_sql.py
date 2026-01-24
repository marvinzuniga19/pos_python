"""
Servicio unificado de Ventas usando SQLAlchemy
Reemplaza el servicio basado en JSON para consistencia total
"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime, date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func, desc, asc

from config.database import SessionLocal, Venta, DetalleVenta, Producto
from pos_system.exceptions import (
    VentaNoEncontradaError, 
    StockInsuficienteError, 
    DatabaseError,
    ValidationError
)
from pos_system.logging_config import get_logger
from pos_system.config import get_config


class VentasManager:
    """Gestor unificado de ventas con SQLAlchemy"""
    
    def __init__(self):
        self.logger = get_logger('ventas')
        self.config = get_config()
        self._iva_porcentaje = self.config.get_iva_porcentaje()
    
    def _get_db(self) -> Session:
        """Obtener sesión de base de datos con manejo de errores"""
        try:
            return SessionLocal()
        except Exception as e:
            self.logger.error(f"Error conectando a base de datos: {e}")
            raise DatabaseError(f"No se puede conectar a la base de datos: {e}")
    
    def crear_venta(self, carrito: List[Dict], usuario_cajero_id: Optional[int] = None,
                    cliente: str = "Cliente general", forma_pago: str = "efectivo",
                    descuento_venta: float = 0.0) -> Venta:
        """
        Crear una nueva venta
        
        Args:
            carrito: Lista de diccionarios con {'producto_id', 'cantidad', 'descuento'}
            usuario_cajero_id: ID del usuario cajero
            cliente: Nombre del cliente
            forma_pago: Forma de pago
            descuento_venta: Descuento general sobre la venta
        """
        if not carrito:
            raise ValidationError("El carrito está vacío")
        
        if descuento_venta < 0 or descuento_venta > 100:
            raise ValidationError("El descuento debe estar entre 0 y 100")
        
        db = self._get_db()
        try:
            # Validar stock y calcular totales
            detalles_venta = []
            subtotal_venta = Decimal('0.00')
            
            for item in carrito:
                producto_id = item.get('producto_id')
                cantidad = int(item.get('cantidad', 0))
                descuento_item = float(item.get('descuento', 0))
                
                if cantidad <= 0:
                    raise ValidationError(f"La cantidad debe ser mayor a 0 para el producto {producto_id}")
                
                if descuento_item < 0 or descuento_item > 100:
                    raise ValidationError(f"Descuento inválido para producto {producto_id}")
                
                # Obtener producto y validar stock
                producto = db.query(Producto).filter(
                    and_(Producto.id == producto_id, Producto.activo == True)
                ).first()
                
                if not producto:
                    raise ValidationError(f"Producto no encontrado o inactivo: {producto_id}")
                
                if producto.stock < cantidad:
                    raise StockInsuficienteError(
                        f"Stock insuficiente para {producto.nombre}. "
                        f"Disponible: {producto.stock}, Solicitado: {cantidad}"
                    )
                
                # Calcular subtotal del item
                precio_unitario = Decimal(str(producto.precio))
                subtotal_item = (precio_unitario * cantidad) * (Decimal('1') - Decimal(str(descuento_item / 100)))
                
                detalles_venta.append({
                    'producto': producto,
                    'cantidad': cantidad,
                    'precio_unitario': float(precio_unitario),
                    'descuento_porcentaje': descuento_item,
                    'subtotal': float(subtotal_item)
                })
                
                subtotal_venta += subtotal_item
            
            # Calcular totales de la venta
            iva_monto = subtotal_venta * (Decimal(str(self._iva_porcentaje)) / Decimal('100'))
            total_venta = subtotal_venta + iva_monto
            
            # Aplicar descuento general sobre el total
            if descuento_venta > 0:
                descuento_total = total_venta * (Decimal(str(descuento_venta / 100)))
                total_venta -= descuento_total
            
            # Crear venta
            venta = Venta(
                usuario_cajero_id=usuario_cajero_id,
                cliente=cliente.strip() if cliente else "Cliente general",
                subtotal=float(subtotal_venta),
                iva_porcentaje=self._iva_porcentaje,
                iva_monto=float(iva_monto),
                descuento=descuento_venta,
                total=float(total_venta),
                forma_pago=forma_pago.lower().strip(),
                estado='completada'
            )
            
            db.add(venta)
            db.flush()  # Para obtener el ID de la venta
            
            # Crear detalles y actualizar stock
            for detalle_data in detalles_venta:
                detalle = DetalleVenta(
                    venta_id=venta.id,
                    producto_id=detalle_data['producto'].id,
                    cantidad=detalle_data['cantidad'],
                    precio_unitario=detalle_data['precio_unitario'],
                    descuento_porcentaje=detalle_data['descuento_porcentaje'],
                    subtotal=detalle_data['subtotal']
                )
                db.add(detalle)
                
                # Actualizar stock
                producto = detalle_data['producto']
                producto.stock -= detalle_data['cantidad']
                producto.fecha_actualizacion = datetime.utcnow()
            
            db.commit()
            db.refresh(venta)
            
            # Cargar la venta con sus detalles para retorno
            venta_completa = db.query(Venta).options(
                joinedload(Venta.detalles).joinedload(DetalleVenta.producto)
            ).filter(Venta.id == venta.id).first()
            
            self.logger.info(f"Venta creada: {venta.id} - Total: ${venta.total:.2f} - Items: {len(detalles_venta)}")
            return venta_completa
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"Error creando venta: {e}")
            if isinstance(e, (ValidationError, StockInsuficienteError, DatabaseError)):
                raise
            raise DatabaseError(f"Error al crear venta: {e}")
        finally:
            db.close()
    
    def obtener_venta(self, venta_id: str) -> Optional[Venta]:
        """Obtener una venta por su ID con todos sus detalles"""
        db = self._get_db()
        try:
            venta = db.query(Venta).options(
                joinedload(Venta.detalles).joinedload(DetalleVenta.producto),
                joinedload(Venta.cajero)
            ).filter(Venta.id == venta_id).first()
            
            if not venta:
                self.logger.warning(f"Venta no encontrada: {venta_id}")
                return None
            
            self.logger.debug(f"Venta obtenida: {venta.id}")
            return venta
            
        except Exception as e:
            self.logger.error(f"Error obteniendo venta {venta_id}: {e}")
            raise DatabaseError(f"Error al obtener venta: {e}")
        finally:
            db.close()
    
    def buscar_ventas(self, termino: str = "", cliente: str = "", forma_pago: str = "",
                      estado: str = "", fecha_inicio: Optional[date] = None,
                      fecha_fin: Optional[date] = None, page: int = 1,
                      per_page: int = None) -> Tuple[List[Venta], int]:
        """Buscar ventas con filtros avanzados y paginación"""
        if per_page is None:
            per_page = self.config.get('DEFAULT_PAGE_SIZE', 50)
        
        max_per_page = self.config.get('MAX_PAGE_SIZE', 200)
        if per_page > max_per_page:
            per_page = max_per_page
        
        db = self._get_db()
        try:
            query = db.query(Venta).options(
                joinedload(Venta.detalles).joinedload(DetalleVenta.producto),
                joinedload(Venta.cajero)
            )
            
            # Aplicar filtros
            if termino:
                termino = f"%{termino.lower()}%"
                query = query.filter(
                    or_(
                        Venta.cliente.ilike(termino),
                        Venta.id.ilike(termino)
                    )
                )
            
            if cliente:
                query = query.filter(Venta.cliente.ilike(f"%{cliente}%"))
            
            if forma_pago:
                query = query.filter(Venta.forma_pago == forma_pago.lower())
            
            if estado:
                query = query.filter(Venta.estado == estado.lower())
            
            if fecha_inicio:
                query = query.filter(Venta.fecha >= fecha_inicio)
            
            if fecha_fin:
                # Agregar un día a la fecha fin para incluir el día completo
                fecha_fin_con_hora = datetime.combine(fecha_fin, datetime.max.time())
                query = query.filter(Venta.fecha <= fecha_fin_con_hora)
            
            # Contar total para paginación
            total = query.count()
            
            # Aplicar ordenamiento y paginación
            offset = (page - 1) * per_page
            ventas = query.order_by(desc(Venta.fecha)).offset(offset).limit(per_page).all()
            
            self.logger.info(f"Búsqueda ventas: {len(ventas)} resultados de {total} totales")
            return ventas, total
            
        except Exception as e:
            self.logger.error(f"Error buscando ventas: {e}")
            raise DatabaseError(f"Error al buscar ventas: {e}")
        finally:
            db.close()
    
    def obtener_ventas_del_dia(self, fecha: Optional[date] = None) -> List[Venta]:
        """Obtener todas las ventas de un día específico"""
        if fecha is None:
            fecha = date.today()
        
        ventas, _ = self.buscar_ventas(
            fecha_inicio=fecha,
            fecha_fin=fecha,
            per_page=1000  # Límite alto para obtener todas del día
        )
        return ventas
    
    def obtener_ventas_de_la_semana(self) -> List[Venta]:
        """Obtener ventas de la semana actual"""
        hoy = date.today()
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        
        ventas, _ = self.buscar_ventas(
            fecha_inicio=inicio_semana,
            fecha_fin=hoy,
            per_page=1000
        )
        return ventas
    
    def obtener_ventas_del_mes(self) -> List[Venta]:
        """Obtener ventas del mes actual"""
        hoy = date.today()
        inicio_mes = date(hoy.year, hoy.month, 1)
        
        ventas, _ = self.buscar_ventas(
            fecha_inicio=inicio_mes,
            fecha_fin=hoy,
            per_page=1000
        )
        return ventas
    
    def cancelar_venta(self, venta_id: str, motivo: str = "Cancelación solicitada") -> bool:
        """Cancelar una venta y devolver stock"""
        db = self._get_db()
        try:
            venta = db.query(Venta).options(
                joinedload(Venta.detalles).joinedload(DetalleVenta.producto)
            ).filter(Venta.id == venta_id).first()
            
            if not venta:
                raise VentaNoEncontradaError(f"Venta no encontrada: {venta_id}")
            
            if venta.estado != 'completada':
                raise ValidationError(f"No se puede cancelar una venta con estado: {venta.estado}")
            
            # Devolver stock de cada producto
            for detalle in venta.detalles:
                producto = detalle.producto
                producto.stock += detalle.cantidad
                producto.fecha_actualizacion = datetime.utcnow()
            
            # Cambiar estado de la venta
            venta.estado = 'cancelada'
            venta.fecha_actualizacion = datetime.utcnow()
            
            db.commit()
            
            self.logger.info(f"Venta cancelada: {venta_id} - Motivo: {motivo}")
            return True
            
        except Exception as e:
            db.rollback()
            self.logger.error(f"Error cancelando venta {venta_id}: {e}")
            if isinstance(e, (VentaNoEncontradaError, ValidationError, DatabaseError)):
                raise
            raise DatabaseError(f"Error al cancelar venta: {e}")
        finally:
            db.close()
    
    def obtener_productos_mas_vendidos(self, limite: int = 10, 
                                      fecha_inicio: Optional[date] = None,
                                      fecha_fin: Optional[date] = None) -> List[Dict]:
        """Obtener los productos más vendidos con filtros de fecha"""
        db = self._get_db()
        try:
            query = db.query(
                Producto.id,
                Producto.nombre,
                func.sum(DetalleVenta.cantidad).label('total_vendido'),
                func.sum(DetalleVenta.subtotal).label('total_ingresos')
            ).join(
                DetalleVenta, Producto.id == DetalleVenta.producto_id
            ).join(
                Venta, DetalleVenta.venta_id == Venta.id
            ).filter(
                Venta.estado == 'completada'
            )
            
            if fecha_inicio:
                query = query.filter(Venta.fecha >= fecha_inicio)
            
            if fecha_fin:
                fecha_fin_con_hora = datetime.combine(fecha_fin, datetime.max.time())
                query = query.filter(Venta.fecha <= fecha_fin_con_hora)
            
            resultados = query.group_by(
                Producto.id, Producto.nombre
            ).order_by(
                desc(func.sum(DetalleVenta.cantidad))
            ).limit(limite).all()
            
            productos_vendidos = [
                {
                    'producto_id': resultado.id,
                    'nombre': resultado.nombre,
                    'cantidad_vendida': int(resultado.total_vendido),
                    'ingresos_totales': float(resultado.total_ingresos)
                }
                for resultado in resultados
            ]
            
            self.logger.info(f"Productos más vendidos obtenidos: {len(productos_vendidos)}")
            return productos_vendidos
            
        except Exception as e:
            self.logger.error(f"Error obteniendo productos más vendidos: {e}")
            raise DatabaseError(f"Error al obtener productos más vendidos: {e}")
        finally:
            db.close()
    
    def obtener_metricas_diarias(self, dias: int = 30) -> List[Dict]:
        """Obtener métricas de ventas diarias"""
        db = self._get_db()
        try:
            fecha_fin = date.today()
            fecha_inicio = fecha_fin - timedelta(days=dias - 1)
            
            # Obtener resumen diario usando SQL directo para mejor performance
            query = db.query(
                func.date(Venta.fecha).label('fecha'),
                func.count(Venta.id).label('cantidad_ventas'),
                func.sum(Venta.total).label('total_ventas'),
                func.avg(Venta.total).label('promedio_venta'),
                func.sum(Venta.subtotal).label('subtotal_ventas')
            ).filter(
                and_(
                    Venta.fecha >= fecha_inicio,
                    Venta.fecha <= datetime.combine(fecha_fin, datetime.max.time()),
                    Venta.estado == 'completada'
                )
            ).group_by(
                func.date(Venta.fecha)
            ).order_by('fecha').all()
            
            # Obtener productos vendidos por día
            productos_por_dia = {}
            for resultado in query:
                fecha_str = resultado.fecha
                if hasattr(fecha_str, 'isoformat'):
                    fecha_str = fecha_str.isoformat()
                productos_query = db.query(func.sum(DetalleVenta.cantidad)).join(
                    Venta, DetalleVenta.venta_id == Venta.id
                ).filter(
                    and_(
                        func.date(Venta.fecha) == resultado.fecha,
                        Venta.estado == 'completada'
                    )
                ).scalar()
                
                productos_por_dia[fecha_str] = int(productos_query or 0)
            
            metricas = []
            for resultado in query:
                # SQLite returns strings for dates, PostgreSQL returns date objects
                fecha_iso = resultado.fecha
                if hasattr(fecha_iso, 'isoformat'):
                    fecha_iso = fecha_iso.isoformat()
                
                metricas.append({
                    'fecha': fecha_iso,
                    'cantidad_ventas': int(resultado.cantidad_ventas),
                    'total_ventas': float(resultado.total_ventas or 0),
                    'promedio_venta': float(resultado.promedio_venta or 0),
                    'subtotal_ventas': float(resultado.subtotal_ventas or 0),
                    'productos_vendidos': productos_por_dia.get(fecha_iso, 0)
                })
            
            self.logger.info(f"Métricas diarias obtenidas: {len(metricas)} días")
            return metricas
            
        except Exception as e:
            self.logger.error(f"Error obteniendo métricas diarias: {e}")
            raise DatabaseError(f"Error al obtener métricas diarias: {e}")
        finally:
            db.close()
    
    def generar_reporte_ventas(self, fecha_inicio: Optional[date] = None,
                              fecha_fin: Optional[date] = None) -> Dict:
        """Generar reporte completo de ventas"""
        try:
            # Fechas por defecto (últimos 30 días)
            if fecha_inicio is None:
                fecha_fin = date.today()
                fecha_inicio = fecha_fin - timedelta(days=30)
            
            ventas, total_ventas = self.buscar_ventas(
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                per_page=10000
            )
            
            # Calcular resumen
            total_ingresos = sum(float(v.total) for v in ventas)
            total_subtotal = sum(float(v.subtotal) for v in ventas)
            total_iva = sum(float(v.iva_monto) for v in ventas)
            promedio_venta = total_ingresos / len(ventas) if ventas else 0
            
            # Productos más vendidos
            productos_mas_vendidos = self.obtener_productos_mas_vendidos(
                limite=5, fecha_inicio=fecha_inicio, fecha_fin=fecha_fin
            )
            
            # Ventas por forma de pago
            ventas_por_forma_pago = {}
            for venta in ventas:
                forma = venta.forma_pago
                if forma not in ventas_por_forma_pago:
                    ventas_por_forma_pago[forma] = {
                        'cantidad': 0,
                        'total': 0.0
                    }
                ventas_por_forma_pago[forma]['cantidad'] += 1
                ventas_por_forma_pago[forma]['total'] += float(venta.total)
            
            reporte = {
                'timestamp': datetime.utcnow().isoformat(),
                'periodo': {
                    'inicio': fecha_inicio.isoformat(),
                    'fin': (fecha_fin or date.today()).isoformat()
                },
                'resumen': {
                    'total_ventas': len(ventas),
                    'total_ingresos': total_ingresos,
                    'promedio_venta': promedio_venta,
                    'total_iva': total_iva,
                    'total_subtotal': total_subtotal
                },
                'productos_mas_vendidos': productos_mas_vendidos,
                'ventas_por_forma_pago': ventas_por_forma_pago,
                'metricas_diarias': self.obtener_metricas_diarias(
                    dias=((fecha_fin or date.today()) - fecha_inicio).days + 1 if fecha_inicio else 30
                )
            }
            
            self.logger.info(f"Reporte de ventas generado: {reporte['resumen']}")
            return reporte
            
        except Exception as e:
            self.logger.error(f"Error generando reporte ventas: {e}")
            raise DatabaseError(f"Error al generar reporte de ventas: {e}")


# Instancia global del servicio (mantiene compatibilidad con código existente)
ventas_manager = VentasManager()