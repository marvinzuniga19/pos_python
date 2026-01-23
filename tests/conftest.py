"""
Pytest configuration and fixtures for POS system tests
"""
import pytest
import os
import sys
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.database import Base, Usuario, Producto, Venta, DetalleVenta
from pos_system.services.auth import AuthManager
from pos_system.services.inventario_sql import InventarioManager
from pos_system.services.ventas_sql import VentasManager


# Test database URL
TEST_DATABASE_URL = "sqlite:///./test_pos_system.db"


@pytest.fixture(scope="session")
def test_engine():
    """Create test database engine"""
    engine = create_engine(
        TEST_DATABASE_URL, 
        echo=False, 
        connect_args={"check_same_thread": False}
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    yield engine
    
    # Cleanup after all tests
    engine.dispose()
    if os.path.exists("./test_pos_system.db"):
        os.remove("./test_pos_system.db")


@pytest.fixture(scope="function")
def db_session(test_engine):
    """Create a new database session for each test"""
    # Drop all tables and recreate for clean state
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestSessionLocal()
    
    yield session
    
    # Close session
    session.close()
    
    # Drop all tables after test
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def auth_manager():
    """Create AuthManager instance"""
    return AuthManager()


@pytest.fixture
def inventario_manager():
    """Create InventarioManager instance"""
    return InventarioManager()


@pytest.fixture
def ventas_manager():
    """Create VentasManager instance"""
    return VentasManager()


@pytest.fixture
def sample_user(db_session, auth_manager):
    """Create a sample user for testing"""
    auth_manager.create_user(
        username="test_admin",
        password="admin123",
        email="admin@test.com",
        rol="admin",
        nombre_completo="Test Administrator"
    )
    
    user = db_session.query(Usuario).filter(Usuario.username == "test_admin").first()
    return user


@pytest.fixture
def sample_cajero(db_session, auth_manager):
    """Create a sample cashier user"""
    auth_manager.create_user(
        username="test_cajero",
        password="cajero123",
        email="cajero@test.com",
        rol="cajero",
        nombre_completo="Test Cashier"
    )
    
    user = db_session.query(Usuario).filter(Usuario.username == "test_cajero").first()
    return user


@pytest.fixture
def sample_productos(db_session, inventario_manager, sample_user):
    """Create sample products for testing"""
    productos = []
    
    productos_data = [
        {
            "nombre": "Coca Cola 500ml",
            "precio": 15.00,
            "stock": 100,
            "codigo_barras": "7501234567890",
            "categoria": "Bebidas",
            "descripcion": "Refresco de cola"
        },
        {
            "nombre": "Pan Blanco",
            "precio": 25.00,
            "stock": 50,
            "codigo_barras": "7501234567891",
            "categoria": "Panadería",
            "descripcion": "Pan de caja blanco"
        },
        {
            "nombre": "Leche Entera 1L",
            "precio": 22.50,
            "stock": 75,
            "codigo_barras": "7501234567892",
            "categoria": "Lácteos",
            "descripcion": "Leche entera pasteurizada"
        },
        {
            "nombre": "Arroz 1kg",
            "precio": 18.00,
            "stock": 200,
            "codigo_barras": "7501234567893",
            "categoria": "Abarrotes",
            "descripcion": "Arroz blanco grano largo"
        },
        {
            "nombre": "Jabón de Manos",
            "precio": 12.00,
            "stock": 30,
            "codigo_barras": "7501234567894",
            "categoria": "Higiene",
            "descripcion": "Jabón líquido para manos"
        }
    ]
    
    for prod_data in productos_data:
        producto_id = inventario_manager.agregar_producto(
            creado_por=sample_user.id,
            **prod_data
        )
        producto = db_session.query(Producto).filter(Producto.id == producto_id).first()
        productos.append(producto)
    
    return productos


@pytest.fixture
def sample_venta(db_session, ventas_manager, sample_productos, sample_cajero):
    """Create a sample sale for testing"""
    carrito = [
        {
            "producto_id": sample_productos[0].id,
            "cantidad": 2,
            "descuento": 0
        },
        {
            "producto_id": sample_productos[1].id,
            "cantidad": 1,
            "descuento": 0
        }
    ]
    
    venta_id = ventas_manager.crear_venta(
        carrito=carrito,
        usuario_cajero_id=sample_cajero.id,
        cliente="Cliente de Prueba",
        forma_pago="efectivo"
    )
    
    venta = db_session.query(Venta).filter(Venta.id == venta_id).first()
    return venta


@pytest.fixture
def clean_test_files():
    """Clean up test files after tests"""
    yield
    
    # Clean up test PDFs
    test_files = [
        "./test_pos_system.db",
        "./test_factura.pdf"
    ]
    
    for file_path in test_files:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass
