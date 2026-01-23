"""
Configuración de pytest y fixtures compartidos
"""
import pytest
import os

# Configurar entorno de testing para todos los tests
os.environ['ENVIRONMENT'] = 'testing'
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = 'test-secret-key-for-testing'
os.environ['LOG_LEVEL'] = 'WARNING'  # Reducir verbosity en tests


@pytest.fixture(scope='session')
def test_config():
    """Fixture con configuración de testing"""
    return {
        'database_url': 'sqlite:///:memory:',
        'jwt_secret': 'test-secret-key-for-testing',
        'environment': 'testing',
        'log_level': 'WARNING'
    }