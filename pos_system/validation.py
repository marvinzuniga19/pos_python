"""
Módulo de validación y sanitización de datos de entrada
"""
import re
import html
from typing import Any, Optional, Union, List
from email.utils import parseaddr
from datetime import datetime

from pos_system.exceptions import ValidationError


class DataValidator:
    """Clase centralizada para validación y sanitización de datos"""
    
    # Patrones de validación
    PATTERNS = {
        'email': re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'),
        'telefono': re.compile(r'^\+?[\d\s\-\(\)]{8,20}$'),
        'codigo_barras': re.compile(r'^[A-Za-z0-9\-_]{3,50}$'),
        'nombre_producto': re.compile(r'^[A-Za-z0-9\s\-\_\.\(\)\[\]/&%$#@!+]{1,200}$'),
        'username': re.compile(r'^[a-zA-Z0-9_]{3,50}$'),
        'nombre_completo': re.compile(r'^[A-Za-zÁáÉéÍíÓóÚúÑñ\s\-\.]{2,100}$'),
        'direccion': re.compile(r'^[A-Za-z0-9\s\-\.\,\#ºª/]{5,200}$'),
        'categoria': re.compile(r'^[A-Za-z0-9\s\-\_]{1,50}$'),
        'descripcion': re.compile(r'^[A-Za-z0-9\s\-\.\,\;\:\!\?¿¡\(\)\[\]/&%$#@+\n\r]{0,1000}$')
    }
    
    @classmethod
    def sanitize_string(cls, text: str, allow_html: bool = False) -> str:
        """Sanitizar string de entrada"""
        if not isinstance(text, str):
            return ""
        
        # Eliminar espacios en blanco excesivos
        text = text.strip()
        
        if not allow_html:
            # Escapar caracteres HTML
            text = html.escape(text)
        
        # Eliminar caracteres de control excepto nueva línea y tab
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')
        
        return text
    
    @classmethod
    def validate_email(cls, email: str) -> str:
        """Validar y sanitizar email"""
        if not email:
            raise ValidationError("El email es requerido")
        
        email = cls.sanitize_string(email.strip())
        
        # Validación básica con regex
        if not cls.PATTERNS['email'].match(email):
            raise ValidationError("Email inválido")
        
        # Validación adicional con email.utils
        name, addr = parseaddr(email)
        if not addr or '@' not in addr:
            raise ValidationError("Email inválido")
        
        return email.lower()
    
    @classmethod
    def validate_username(cls, username: str) -> str:
        """Validar y sanitizar username"""
        if not username:
            raise ValidationError("El nombre de usuario es requerido")
        
        username = cls.sanitize_string(username.strip())
        
        if not cls.PATTERNS['username'].match(username):
            raise ValidationError("El nombre de usuario debe tener 3-50 caracteres alfanuméricos y guiones bajos")
        
        return username
    
    @classmethod
    def validate_password(cls, password: str) -> str:
        """Validar contraseña"""
        if not password:
            raise ValidationError("La contraseña es requerida")
        
        if len(password) < 6:
            raise ValidationError("La contraseña debe tener al menos 6 caracteres")
        
        if len(password) > 128:
            raise ValidationError("La contraseña es demasiado larga (máximo 128 caracteres)")
        
        return password
    
    @classmethod
    def validate_nombre_completo(cls, nombre: str) -> str:
        """Validar y sanitizar nombre completo"""
        if not nombre:
            raise ValidationError("El nombre completo es requerido")
        
        nombre = cls.sanitize_string(nombre.strip())
        
        if not cls.PATTERNS['nombre_completo'].match(nombre):
            raise ValidationError("Nombre completo inválido. Solo letras, espacios, guiones y puntos")
        
        return nombre.title()  # Capitalizar palabras
    
    @classmethod
    def validate_producto_nombre(cls, nombre: str) -> str:
        """Validar y sanitizar nombre de producto"""
        if not nombre:
            raise ValidationError("El nombre del producto es requerido")
        
        nombre = cls.sanitize_string(nombre.strip())
        
        if not cls.PATTERNS['nombre_producto'].match(nombre):
            raise ValidationError("Nombre de producto inválido")
        
        return nombre
    
    @classmethod
    def validate_precio(cls, precio: Union[str, float, int]) -> float:
        """Validar precio"""
        try:
            precio_float = float(precio)
        except (ValueError, TypeError):
            raise ValidationError("Precio inválido")
        
        if precio_float <= 0:
            raise ValidationError("El precio debe ser mayor a 0")
        
        if precio_float > 999999.99:
            raise ValidationError("El precio es demasiado alto")
        
        # Redondear a 2 decimales
        return round(precio_float, 2)
    
    @classmethod
    def validate_stock(cls, stock: Union[str, float, int]) -> int:
        """Validar cantidad de stock"""
        try:
            stock_int = int(float(stock))
        except (ValueError, TypeError):
            raise ValidationError("Cantidad de stock inválida")
        
        if stock_int < 0:
            raise ValidationError("El stock no puede ser negativo")
        
        if stock_int > 999999:
            raise ValidationError("Cantidad de stock demasiado alta")
        
        return stock_int
    
    @classmethod
    def validate_codigo_barras(cls, codigo: str) -> Optional[str]:
        """Validar y sanitizar código de barras"""
        if not codigo:
            return None
        
        codigo = cls.sanitize_string(codigo.strip().upper())
        
        if not codigo:
            return None
        
        if not cls.PATTERNS['codigo_barras'].match(codigo):
            raise ValidationError("Código de barras inválido. Solo letras, números, guiones y guiones bajos")
        
        return codigo
    
    @classmethod
    def validate_categoria(cls, categoria: str) -> Optional[str]:
        """Validar y sanitizar categoría"""
        if not categoria:
            return None
        
        categoria = cls.sanitize_string(categoria.strip())
        
        if not categoria:
            return None
        
        if not cls.PATTERNS['categoria'].match(categoria):
            raise ValidationError("Categoría inválida")
        
        return categoria.title()  # Capitalizar palabras
    
    @classmethod
    def validate_descripcion(cls, descripcion: str) -> Optional[str]:
        """Validar y sanitizar descripción"""
        if not descripcion:
            return None
        
        descripcion = cls.sanitize_string(descripcion.strip())
        
        if not descripcion:
            return None
        
        if not cls.PATTERNS['descripcion'].match(descripcion):
            raise ValidationError("Descripción inválida")
        
        return descripcion
    
    @classmethod
    def validate_telefono(cls, telefono: str) -> Optional[str]:
        """Validar y sanitizar teléfono"""
        if not telefono:
            return None
        
        telefono = cls.sanitize_string(telefono.strip())
        
        if not telefono:
            return None
        
        if not cls.PATTERNS['telefono'].match(telefono):
            raise ValidationError("Teléfono inválido")
        
        return telefono
    
    @classmethod
    def validate_direccion(cls, direccion: str) -> str:
        """Validar y sanitizar dirección"""
        if not direccion:
            raise ValidationError("La dirección es requerida")
        
        direccion = cls.sanitize_string(direccion.strip())
        
        if not cls.PATTERNS['direccion'].match(direccion):
            raise ValidationError("Dirección inválida")
        
        return direccion
    
    @classmethod
    def validate_rol(cls, rol: str) -> str:
        """Validar rol de usuario"""
        roles_validos = ['admin', 'cajero', 'supervisor']
        
        if not rol:
            raise ValidationError("El rol es requerido")
        
        rol = cls.sanitize_string(rol.strip().lower())
        
        if rol not in roles_validos:
            raise ValidationError(f"Rol inválido. Roles válidos: {', '.join(roles_validos)}")
        
        return rol
    
    @classmethod
    def validate_forma_pago(cls, forma_pago: str) -> str:
        """Validar forma de pago"""
        formas_validas = ['efectivo', 'tarjeta', 'transferencia', 'cheque', 'otro']
        
        if not forma_pago:
            return 'efectivo'  # Default
        
        forma_pago = cls.sanitize_string(forma_pago.strip().lower())
        
        if forma_pago not in formas_validas:
            raise ValidationError(f"Forma de pago inválida. Formas válidas: {', '.join(formas_validas)}")
        
        return forma_pago
    
    @classmethod
    def validate_porcentaje(cls, valor: Union[str, float, int], min_val: float = 0, max_val: float = 100) -> float:
        """Validar porcentaje (descuento, IVA, etc.)"""
        try:
            valor_float = float(valor)
        except (ValueError, TypeError):
            raise ValidationError("Valor porcentual inválido")
        
        if valor_float < min_val or valor_float > max_val:
            raise ValidationError(f"El valor debe estar entre {min_val}% y {max_val}%")
        
        return round(valor_float, 2)
    
    @classmethod
    def validate_paginacion(cls, page: int, per_page: int, max_per_page: int = 200) -> tuple[int, int]:
        """Validar parámetros de paginación"""
        if page < 1:
            raise ValidationError("La página debe ser mayor a 0")
        
        if per_page < 1:
            raise ValidationError("El tamaño de página debe ser mayor a 0")
        
        if per_page > max_per_page:
            raise ValidationError(f"El tamaño de página no puede exceder {max_per_page}")
        
        return page, per_page
    
    @classmethod
    def validate_cliente(cls, cliente: str) -> str:
        """Validar nombre de cliente"""
        if not cliente:
            return "Cliente general"
        
        cliente = cls.sanitize_string(cliente.strip())
        
        if not cliente:
            return "Cliente general"
        
        if len(cliente) > 100:
            raise ValidationError("El nombre del cliente es demasiado largo")
        
        return cliente
    
    @classmethod
    def validate_fecha(cls, fecha_str: str) -> datetime:
        """Validar fecha en formato ISO"""
        if not fecha_str:
            raise ValidationError("La fecha es requerida")
        
        try:
            # Intentar parsear como ISO
            fecha = datetime.fromisoformat(fecha_str.replace('Z', '+00:00'))
            return fecha
        except ValueError:
            # Intentar otros formatos comunes
            formatos_comunes = [
                '%Y-%m-%d',
                '%Y-%m-%d %H:%M:%S',
                '%d/%m/%Y',
                '%d/%m/%Y %H:%M:%S'
            ]
            
            for formato in formatos_comunes:
                try:
                    fecha = datetime.strptime(fecha_str, formato)
                    return fecha
                except ValueError:
                    continue
            
            raise ValidationError("Formato de fecha inválido. Use YYYY-MM-DD o DD/MM/YYYY")
    
    @classmethod
    def validate_non_negative_int(cls, valor: Union[str, int], field_name: str = "valor") -> int:
        """Validar entero no negativo"""
        try:
            valor_int = int(valor)
        except (ValueError, TypeError):
            raise ValidationError(f"{field_name} debe ser un número entero")
        
        if valor_int < 0:
            raise ValidationError(f"{field_name} no puede ser negativo")
        
        return valor_int
    
    @classmethod
    def validate_length(cls, valor: str, min_len: int = 0, max_len: int = 1000, field_name: str = "valor") -> str:
        """Validar longitud de string"""
        if not isinstance(valor, str):
            valor = str(valor)
        
        if len(valor) < min_len:
            raise ValidationError(f"{field_name} debe tener al menos {min_len} caracteres")
        
        if len(valor) > max_len:
            raise ValidationError(f"{field_name} no puede exceder {max_len} caracteres")
        
        return valor
    
    @classmethod
    def sanitize_numeric_input(cls, valor: str, allow_decimal: bool = True) -> Optional[Union[int, float]]:
        """Sanitizar y convertir entrada numérica"""
        if not valor:
            return None
        
        # Limpiar caracteres no numéricos (excepto punto y signo negativo)
        cleaned = re.sub(r'[^\d\.-]', '', str(valor).strip())
        
        if not cleaned:
            return None
        
        try:
            if allow_decimal and '.' in cleaned:
                return float(cleaned)
            else:
                return int(cleaned)
        except ValueError:
            return None


# Instancia global para uso directo
validator = DataValidator()


# Funciones de conveniencia para uso directo
def validate_user_input(data: dict, rules: dict) -> dict:
    """
    Validar un diccionario de datos según reglas especificadas
    
    Args:
        data: Diccionario con datos a validar
        rules: Diccionario con reglas de validación
               Ej: {'nombre': 'required|string', 'edad': 'required|int|min:18'}
    
    Returns:
        Diccionario con datos validados y sanitizados
    """
    validated_data = {}
    
    for field, rule in rules.items():
        value = data.get(field)
        
        # Parsear regla
        rule_parts = rule.split('|')
        is_required = 'required' in rule_parts
        field_type = None
        
        for part in rule_parts:
            if part in ['required', 'optional']:
                continue
            elif ':' in part:
                key, val = part.split(':', 1)
                if key in ['min', 'max', 'length']:
                    # Reglas de longitud o valor mínimo/máximo
                    pass
            else:
                field_type = part
        
        # Validar requerido
        if is_required and (value is None or value == ''):
            raise ValidationError(f"El campo '{field}' es requerido")
        
        # Si no es requerido y está vacío, saltar
        if not is_required and (value is None or value == ''):
            continue
        
        # Validar según tipo
        if field_type == 'string':
            validated_data[field] = validator.sanitize_string(str(value))
        elif field_type == 'email':
            validated_data[field] = validator.validate_email(str(value))
        elif field_type == 'int':
            validated_data[field] = validator.validate_non_negative_int(value, field)
        elif field_type == 'float':
            validated_data[field] = validator.validate_precio(value)
        elif field_type == 'username':
            validated_data[field] = validator.validate_username(str(value))
        elif field_type == 'password':
            validated_data[field] = validator.validate_password(str(value))
        else:
            # Por defecto, sanitizar como string
            validated_data[field] = validator.sanitize_string(str(value))
    
    return validated_data