import bcrypt
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict
from sqlalchemy.orm import Session

from config.database import SessionLocal, Usuario
from config.settings import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRE_HOURS

class AuthManager:
    def __init__(self):
        self.secret_key = JWT_SECRET_KEY
        self.algorithm = JWT_ALGORITHM
        self.expire_hours = JWT_EXPIRE_HOURS
    
    def hash_password(self, password: str) -> str:
        """Generar hash de contraseña"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        """Verificar contraseña contra hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    def create_access_token(self, user_data: Dict) -> str:
        """Crear token JWT"""
        payload = {
            'user_id': user_data['id'],
            'username': user_data['username'],
            'rol': user_data['rol'],
            'exp': datetime.utcnow() + timedelta(hours=self.expire_hours),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """Verificar y decodificar token JWT"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """Autenticar usuario"""
        db = SessionLocal()
        try:
            user = db.query(Usuario).filter(Usuario.username == username, Usuario.activo == True).first()
            if user and self.verify_password(password, user.password_hash):
                return {
                    'id': user.id,
                    'username': user.username,
                    'rol': user.rol,
                    'nombre_completo': user.nombre_completo,
                    'email': user.email
                }
            return None
        finally:
            db.close()
    
    def create_user(self, username: str, password: str, email: str, rol: str, nombre_completo: str) -> bool:
        """Crear nuevo usuario"""
        db = SessionLocal()
        try:
            # Verificar si usuario ya existe
            if db.query(Usuario).filter(Usuario.username == username).first():
                return False
            if db.query(Usuario).filter(Usuario.email == email).first():
                return False
            
            # Crear nuevo usuario
            hashed_password = self.hash_password(password)
            nuevo_usuario = Usuario(
                username=username,
                password_hash=hashed_password,
                email=email,
                rol=rol,
                nombre_completo=nombre_completo
            )
            
            db.add(nuevo_usuario)
            db.commit()
            return True
        except Exception as e:
            db.rollback()
            return False
        finally:
            db.close()
    
    def update_last_access(self, user_id: int):
        """Actualizar último acceso del usuario"""
        db = SessionLocal()
        try:
            user = db.query(Usuario).filter(Usuario.id == user_id).first()
            if user:
                user.ultimo_acceso = datetime.utcnow()
                db.commit()
        except:
            db.rollback()
        finally:
            db.close()
    
    def get_user_by_id(self, user_id: int) -> Optional[Usuario]:
        """Obtener usuario por ID"""
        db = SessionLocal()
        try:
            return db.query(Usuario).filter(Usuario.id == user_id, Usuario.activo == True).first()
        finally:
            db.close()
    
    def change_password(self, user_id: int, current_password: str, new_password: str) -> bool:
        """Cambiar contraseña de usuario"""
        db = SessionLocal()
        try:
            user = db.query(Usuario).filter(Usuario.id == user_id).first()
            if user and self.verify_password(current_password, user.password_hash):
                user.password_hash = self.hash_password(new_password)
                db.commit()
                return True
            return False
        except:
            db.rollback()
            return False
        finally:
            db.close()

# Instancia global del gestor de autenticación
auth_manager = AuthManager()