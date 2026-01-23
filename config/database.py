from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey, DECIMAL, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import uuid
import os

# Usar SQLite en lugar de PostgreSQL
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./pos_system.db')

Base = declarative_base()

class Usuario(Base):
    __tablename__ = 'usuarios'
    
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True)  # 🆕 Índice para búsquedas de username
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, nullable=False, index=True)  # 🆕 Índice para búsquedas de email
    rol = Column(String(20), nullable=False, index=True)  # 🆕 Índice para filtrar por rol
    nombre_completo = Column(String(100), nullable=False)
    activo = Column(Boolean, default=True, index=True)  # 🆕 Índice para usuarios activos
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    ultimo_acceso = Column(DateTime, index=True)  # 🆕 Índice para último acceso
    
    # Relaciones
    ventas_realizadas = relationship("Venta", back_populates="cajero")
    
    def __repr__(self):
        return f"<Usuario(username='{self.username}', rol='{self.rol}')>"

class Producto(Base):
    __tablename__ = 'productos'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    nombre = Column(String(200), nullable=False, index=True)  # 🆕 Índice para búsquedas
    precio = Column(DECIMAL(10, 2), nullable=False)
    stock = Column(Integer, nullable=False, default=0, index=True)  # 🆕 Índice para stock bajo
    codigo_barras = Column(String(50), unique=True, index=True)  # 🆕 Índice único y buscable
    descripcion = Column(Text)
    categoria = Column(String(100), index=True)  # 🆕 Índice para categorías
    costo = Column(DECIMAL(10, 2))
    precio_con_iva = Column(Boolean, default=True)
    activo = Column(Boolean, default=True, index=True)  # 🆕 Índice para productos activos
    creado_por = Column(Integer, ForeignKey('usuarios.id'))
    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relaciones
    detalles_venta = relationship("DetalleVenta", back_populates="producto")
    
    def __repr__(self):
        return f"<Producto(nombre='{self.nombre}', precio={self.precio}, stock={self.stock})>"

class Venta(Base):
    __tablename__ = 'ventas'
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    usuario_cajero_id = Column(Integer, ForeignKey('usuarios.id'), index=True)  # 🆕 Índice para ventas por cajero
    cliente = Column(String(100), index=True)  # 🆕 Índice para búsquedas por cliente
    subtotal = Column(DECIMAL(10, 2), nullable=False)
    iva_porcentaje = Column(DECIMAL(5, 2), default=15.00)
    iva_monto = Column(DECIMAL(10, 2), nullable=False)
    descuento = Column(DECIMAL(10, 2), default=0)
    total = Column(DECIMAL(10, 2), nullable=False, index=True)  # 🆕 Índice para reportes por totales
    forma_pago = Column(String(50), default='efectivo', index=True)  # 🆕 Índice para reportes por forma pago
    estado = Column(String(20), default='completada', index=True)  # 🆕 Índice para filtrar por estado
    fecha = Column(DateTime, default=datetime.utcnow, index=True)  # 🆕 Índice para reportes por fecha
    
    # Relaciones
    cajero = relationship("Usuario", back_populates="ventas_realizadas")
    detalles = relationship("DetalleVenta", back_populates="venta", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Venta(id='{self.id}', total={self.total}, fecha='{self.fecha}')>"

class DetalleVenta(Base):
    __tablename__ = 'detalle_ventas'
    
    id = Column(Integer, primary_key=True)
    venta_id = Column(String(36), ForeignKey('ventas.id', ondelete='CASCADE'), index=True)  # 🆕 Índice para consultas por venta
    producto_id = Column(String(36), ForeignKey('productos.id'), index=True)  # 🆕 Índice para consultas por producto
    cantidad = Column(Integer, nullable=False)
    precio_unitario = Column(DECIMAL(10, 2), nullable=False)
    descuento_porcentaje = Column(DECIMAL(5, 2), default=0)
    subtotal = Column(DECIMAL(10, 2), nullable=False)
    
    # Relaciones
    venta = relationship("Venta", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_venta")
    
    def __repr__(self):
        return f"<DetalleVenta(producto_id='{self.producto_id}', cantidad={self.cantidad}, subtotal={self.subtotal})>"

class ConfiguracionImpuestos(Base):
    __tablename__ = 'configuracion_impuestos'
    
    id = Column(Integer, primary_key=True)
    nombre = Column(String(50), nullable=False)
    porcentaje = Column(DECIMAL(5, 2), nullable=False)
    activo = Column(Boolean, default=True)
    fecha_actualizacion = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<ConfiguracionImpuestos(nombre='{self.nombre}', porcentaje={self.porcentaje})>"

# Configuración de la base de datos SQLite
engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    Base.metadata.create_all(bind=engine)