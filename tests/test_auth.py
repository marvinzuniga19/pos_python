"""
Unit tests for Authentication Service
Tests password hashing, JWT tokens, user creation, and authentication
"""
import pytest
from datetime import datetime, timedelta
import jwt

from pos_system.services.auth import AuthManager
from config.database import Usuario


@pytest.mark.unit
@pytest.mark.auth
class TestAuthManager:
    """Test suite for AuthManager"""
    
    def test_hash_password(self, auth_manager):
        """Test password hashing"""
        password = "test_password_123"
        hashed = auth_manager.hash_password(password)
        
        assert hashed is not None
        assert hashed != password
        assert len(hashed) > 0
        assert isinstance(hashed, str)
    
    def test_verify_password_correct(self, auth_manager):
        """Test password verification with correct password"""
        password = "test_password_123"
        hashed = auth_manager.hash_password(password)
        
        assert auth_manager.verify_password(password, hashed) is True
    
    def test_verify_password_incorrect(self, auth_manager):
        """Test password verification with incorrect password"""
        password = "test_password_123"
        wrong_password = "wrong_password"
        hashed = auth_manager.hash_password(password)
        
        assert auth_manager.verify_password(wrong_password, hashed) is False
    
    def test_create_access_token(self, auth_manager):
        """Test JWT token creation"""
        user_data = {
            'id': 1,
            'username': 'testuser',
            'rol': 'admin'
        }
        
        token = auth_manager.create_access_token(user_data)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_verify_token_valid(self, auth_manager):
        """Test JWT token verification with valid token"""
        user_data = {
            'id': 1,
            'username': 'testuser',
            'rol': 'admin'
        }
        
        token = auth_manager.create_access_token(user_data)
        payload = auth_manager.verify_token(token)
        
        assert payload is not None
        assert payload['user_id'] == user_data['id']
        assert payload['username'] == user_data['username']
        assert payload['rol'] == user_data['rol']
    
    def test_verify_token_invalid(self, auth_manager):
        """Test JWT token verification with invalid token"""
        invalid_token = "invalid.token.here"
        payload = auth_manager.verify_token(invalid_token)
        
        assert payload is None
    
    def test_verify_token_expired(self, auth_manager):
        """Test JWT token verification with expired token"""
        user_data = {
            'id': 1,
            'username': 'testuser',
            'rol': 'admin'
        }
        
        # Create token with expired time
        payload = {
            'user_id': user_data['id'],
            'username': user_data['username'],
            'rol': user_data['rol'],
            'exp': datetime.utcnow() - timedelta(hours=1),  # Expired 1 hour ago
            'iat': datetime.utcnow()
        }
        
        expired_token = jwt.encode(payload, auth_manager.secret_key, algorithm=auth_manager.algorithm)
        result = auth_manager.verify_token(expired_token)
        
        assert result is None
    
    def test_create_user_success(self, auth_manager, db_session):
        """Test successful user creation"""
        result = auth_manager.create_user(
            username="newuser",
            password="password123",
            email="newuser@test.com",
            rol="cajero",
            nombre_completo="New User"
        )
        
        assert result is True
        
        # Verify user was created in database
        user = db_session.query(Usuario).filter(Usuario.username == "newuser").first()
        assert user is not None
        assert user.email == "newuser@test.com"
        assert user.rol == "cajero"
        assert user.nombre_completo == "New User"
    
    def test_create_user_duplicate_username(self, auth_manager, sample_user):
        """Test user creation with duplicate username"""
        result = auth_manager.create_user(
            username="test_admin",  # Already exists
            password="password123",
            email="different@test.com",
            rol="cajero",
            nombre_completo="Different User"
        )
        
        assert result is False
    
    def test_create_user_duplicate_email(self, auth_manager, sample_user):
        """Test user creation with duplicate email"""
        result = auth_manager.create_user(
            username="different_user",
            password="password123",
            email="admin@test.com",  # Already exists
            rol="cajero",
            nombre_completo="Different User"
        )
        
        assert result is False
    
    def test_authenticate_user_success(self, auth_manager, sample_user):
        """Test successful user authentication"""
        user_data = auth_manager.authenticate_user("test_admin", "admin123")
        
        assert user_data is not None
        assert user_data['username'] == "test_admin"
        assert user_data['rol'] == "admin"
        assert user_data['nombre_completo'] == "Test Administrator"
        assert user_data['email'] == "admin@test.com"
    
    def test_authenticate_user_wrong_password(self, auth_manager, sample_user):
        """Test authentication with wrong password"""
        user_data = auth_manager.authenticate_user("test_admin", "wrong_password")
        
        assert user_data is None
    
    def test_authenticate_user_nonexistent(self, auth_manager):
        """Test authentication with non-existent user"""
        user_data = auth_manager.authenticate_user("nonexistent", "password")
        
        assert user_data is None
    
    def test_get_user_by_id(self, auth_manager, sample_user):
        """Test getting user by ID"""
        user = auth_manager.get_user_by_id(sample_user.id)
        
        assert user is not None
        assert user.username == "test_admin"
        assert user.rol == "admin"
    
    def test_get_user_by_id_nonexistent(self, auth_manager):
        """Test getting non-existent user by ID"""
        user = auth_manager.get_user_by_id(99999)
        
        assert user is None
    
    def test_change_password_success(self, auth_manager, sample_user):
        """Test successful password change"""
        result = auth_manager.change_password(
            sample_user.id,
            "admin123",  # Current password
            "new_password_456"  # New password
        )
        
        assert result is True
        
        # Verify can authenticate with new password
        user_data = auth_manager.authenticate_user("test_admin", "new_password_456")
        assert user_data is not None
        
        # Verify cannot authenticate with old password
        user_data = auth_manager.authenticate_user("test_admin", "admin123")
        assert user_data is None
    
    def test_change_password_wrong_current(self, auth_manager, sample_user):
        """Test password change with wrong current password"""
        result = auth_manager.change_password(
            sample_user.id,
            "wrong_password",
            "new_password_456"
        )
        
        assert result is False
        
        # Verify old password still works
        user_data = auth_manager.authenticate_user("test_admin", "admin123")
        assert user_data is not None
    
    def test_update_last_access(self, auth_manager, sample_user, db_session):
        """Test updating last access timestamp"""
        # Get initial last access
        initial_access = sample_user.ultimo_acceso
        
        # Update last access
        auth_manager.update_last_access(sample_user.id)
        
        # Refresh user from database
        db_session.refresh(sample_user)
        
        # Verify last access was updated
        assert sample_user.ultimo_acceso is not None
        if initial_access:
            assert sample_user.ultimo_acceso > initial_access
