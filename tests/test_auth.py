"""
Tests para el módulo de autenticación
"""
import pytest
import os
import bcrypt
from datetime import datetime, timedelta

# Configurar entorno de testing
os.environ['ENVIRONMENT'] = 'testing'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = 'test-secret-key-for-testing'

from pos_system.services.auth import AuthManager
from pos_system.exceptions import AuthenticationError, AuthorizationError, ValidationError
from config.database import create_tables, SessionLocal


@pytest.fixture
def auth_manager():
    """Fixture para crear instancia del gestor de autenticación"""
    return AuthManager()


@pytest.fixture
def db_session():
    """Fixture para crear base de datos de prueba en memoria"""
    engine = create_tables()
    session = SessionLocal()
    yield session
    session.close()


class TestAuthManager:
    """Tests para AuthManager"""
    
    def test_hash_password(self, auth_manager):
        """Test hashing de contraseña"""
        password = "test123"
        hashed = auth_manager.hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 50  # bcrypt hash length
        assert hashed.startswith('$2b$')  # bcrypt prefix
    
    def test_verify_password_correct(self, auth_manager):
        """Test verificación de contraseña correcta"""
        password = "test123"
        hashed = auth_manager.hash_password(password)
        
        result = auth_manager.verify_password(password, hashed)
        assert result is True
    
    def test_verify_password_incorrect(self, auth_manager):
        """Test verificación de contraseña incorrecta"""
        password = "test123"
        wrong_password = "wrong123"
        hashed = auth_manager.hash_password(password)
        
        result = auth_manager.verify_password(wrong_password, hashed)
        assert result is False
    
    def test_create_user_success(self, auth_manager):
        """Test crear usuario exitosamente"""
        result = auth_manager.create_user(
            username="testuser",
            password="testpass123",
            email="test@example.com",
            rol="cajero",
            nombre_completo="Test User"
        )
        
        assert result is True
        
        # Verificar que el usuario existe
        user_data = auth_manager.authenticate_user("testuser", "testpass123")
        assert user_data is not None
        assert user_data['username'] == "testuser"
        assert user_data['email'] == "test@example.com"
        assert user_data['rol'] == "cajero"
    
    def test_create_user_duplicate_username(self, auth_manager):
        """Test crear usuario con username duplicado"""
        # Crear primer usuario
        auth_manager.create_user(
            username="duplicate",
            password="test123",
            email="first@example.com",
            rol="cajero",
            nombre_completo="First User"
        )
        
        # Intentar crear segundo usuario con mismo username
        result = auth_manager.create_user(
            username="duplicate",
            password="test456",
            email="second@example.com",
            rol="admin",
            nombre_completo="Second User"
        )
        
        assert result is False
    
    def test_create_user_invalid_email(self, auth_manager):
        """Test crear usuario con email inválido"""
        with pytest.raises(ValidationError, match="Email inválido"):
            auth_manager.create_user(
                username="testuser",
                password="test123",
                email="invalid-email",
                rol="cajero",
                nombre_completo="Test User"
            )
    
    def test_create_user_short_password(self, auth_manager):
        """Test crear usuario con contraseña muy corta"""
        with pytest.raises(ValidationError, match="contraseña.*6 caracteres"):
            auth_manager.create_user(
                username="testuser",
                password="123",
                email="test@example.com",
                rol="cajero",
                nombre_completo="Test User"
            )
    
    def test_create_user_invalid_rol(self, auth_manager):
        """Test crear usuario con rol inválido"""
        with pytest.raises(ValidationError, match="Rol inválido"):
            auth_manager.create_user(
                username="testuser",
                password="test123",
                email="test@example.com",
                rol="invalid_rol",
                nombre_completo="Test User"
            )
    
    def test_authenticate_user_success(self, auth_manager):
        """Test autenticar usuario exitosamente"""
        # Crear usuario primero
        auth_manager.create_user(
            username="authuser",
            password="authpass123",
            email="auth@example.com",
            rol="admin",
            nombre_completo="Auth User"
        )
        
        # Autenticar
        user_data = auth_manager.authenticate_user("authuser", "authpass123")
        
        assert user_data is not None
        assert user_data['username'] == "authuser"
        assert user_data['rol'] == "admin"
        assert 'id' in user_data
        assert 'nombre_completo' in user_data
        assert 'token' not in user_data  # No debe incluir token
    
    def test_authenticate_user_wrong_password(self, auth_manager):
        """Test autenticar con contraseña incorrecta"""
        # Crear usuario primero
        auth_manager.create_user(
            username="wronguser",
            password="correctpass",
            email="wrong@example.com",
            rol="cajero",
            nombre_completo="Wrong User"
        )
        
        # Intentar autenticar con contraseña incorrecta
        user_data = auth_manager.authenticate_user("wronguser", "wrongpass")
        
        assert user_data is None
    
    def test_authenticate_user_nonexistent(self, auth_manager):
        """Test autenticar usuario inexistente"""
        user_data = auth_manager.authenticate_user("nonexistent", "password")
        assert user_data is None
    
    def test_authenticate_user_inactive(self, auth_manager):
        """Test autenticar usuario inactivo"""
        # Crear usuario primero
        auth_manager.create_user(
            username="inactiveuser",
            password="testpass123",
            email="inactive@example.com",
            rol="cajero",
            nombre_completo="Inactive User"
        )
        
        # Desactivar usuario directamente en la base de datos
        db = SessionLocal()
        from config.database import Usuario
        user = db.query(Usuario).filter(Usuario.username == "inactiveuser").first()
        user.activo = False
        db.commit()
        db.close()
        
        # Intentar autenticar
        user_data = auth_manager.authenticate_user("inactiveuser", "testpass123")
        assert user_data is None
    
    def test_create_access_token(self, auth_manager):
        """Test crear token de acceso"""
        user_data = {
            'id': 1,
            'username': 'testuser',
            'rol': 'admin'
        }
        
        token = auth_manager.create_access_token(user_data)
        
        assert token is not None
        assert len(token) > 100  # JWT token length
        assert isinstance(token, str)
    
    def test_verify_token_success(self, auth_manager):
        """Test verificar token válido"""
        # Crear usuario
        auth_manager.create_user(
            username="tokenuser",
            password="tokenpass123",
            email="token@example.com",
            rol="admin",
            nombre_completo="Token User"
        )
        
        # Autenticar y obtener token
        user_data = auth_manager.authenticate_user("tokenuser", "tokenpass123")
        token = auth_manager.create_access_token(user_data)
        
        # Verificar token
        decoded = auth_manager.verify_token(token)
        
        assert decoded is not None
        assert decoded['username'] == "tokenuser"
        assert decoded['rol'] == "admin"
    
    def test_verify_token_invalid(self, auth_manager):
        """Test verificar token inválido"""
        invalid_token = "invalid.jwt.token"
        
        decoded = auth_manager.verify_token(invalid_token)
        assert decoded is None
    
    def test_verify_token_expired(self, auth_manager):
        """Test verificar token expirado"""
        # Crear token con expiración muy corta (manipulación directa para testing)
        import jwt
        from datetime import datetime, timedelta
        
        payload = {
            'user_id': 1,
            'username': 'testuser',
            'rol': 'admin',
            'exp': datetime.utcnow() - timedelta(hours=1)  # Expirado
        }
        
        expired_token = jwt.encode(
            payload,
            auth_manager.secret_key,
            algorithm=auth_manager.algorithm
        )
        
        decoded = auth_manager.verify_token(expired_token)
        assert decoded is None
    
    def test_update_last_access(self, auth_manager):
        """Test actualizar último acceso"""
        # Crear usuario
        auth_manager.create_user(
            username="accessuser",
            password="accesspass123",
            email="access@example.com",
            rol="cajero",
            nombre_completo="Access User"
        )
        
        # Actualizar último acceso
        result = auth_manager.update_last_access("accessuser")
        
        assert result is True
        
        # Verificar que se actualizó (no podemos verificar el tiempo exacto sin consulta directa)
        result_noexist = auth_manager.update_last_access("nonexistent")
        assert result_noexist is False
    
    def test_change_password_success(self, auth_manager):
        """Test cambiar contraseña exitosamente"""
        # Crear usuario
        auth_manager.create_user(
            username="changepass",
            password="oldpass123",
            email="change@example.com",
            rol="cajero",
            nombre_completo="Change Pass"
        )
        
        # Cambiar contraseña
        result = auth_manager.change_password("changepass", "oldpass123", "newpass456")
        
        assert result is True
        
        # Verificar que la contraseña antigua no funciona
        old_auth = auth_manager.authenticate_user("changepass", "oldpass123")
        assert old_auth is None
        
        # Verificar que la contraseña nueva funciona
        new_auth = auth_manager.authenticate_user("changepass", "newpass456")
        assert new_auth is not None
        assert new_auth['username'] == "changepass"
    
    def test_change_password_wrong_current(self, auth_manager):
        """Test cambiar contraseña con contraseña actual incorrecta"""
        # Crear usuario
        auth_manager.create_user(
            username="wrongchange",
            password="correctpass",
            email="wrongchange@example.com",
            rol="cajero",
            nombre_completo="Wrong Change"
        )
        
        # Intentar cambiar con contraseña incorrecta
        with pytest.raises(AuthenticationError, match="contraseña actual.*incorrecta"):
            auth_manager.change_password("wrongchange", "wrongpass", "newpass")
    
    def test_change_password_nonexistent_user(self, auth_manager):
        """Test cambiar contraseña de usuario inexistente"""
        with pytest.raises(AuthenticationError, match="Usuario no encontrado"):
            auth_manager.change_password("nonexistent", "oldpass", "newpass")
    
    def test_get_user_by_id(self, auth_manager):
        """Test obtener usuario por ID"""
        # Crear usuario
        auth_manager.create_user(
            username="iduser",
            password="testpass123",
            email="id@example.com",
            rol="admin",
            nombre_completo="ID User"
        )
        
        # Obtener por username primero para saber el ID
        user_data = auth_manager.authenticate_user("iduser", "testpass123")
        
        # Obtener por ID
        user_by_id = auth_manager.get_user_by_id(user_data['id'])
        
        assert user_by_id is not None
        assert user_by_id['username'] == "iduser"
        assert user_by_id['id'] == user_data['id']
    
    def test_get_user_by_id_nonexistent(self, auth_manager):
        """Test obtener usuario por ID inexistente"""
        user_by_id = auth_manager.get_user_by_id(99999)
        assert user_by_id is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])