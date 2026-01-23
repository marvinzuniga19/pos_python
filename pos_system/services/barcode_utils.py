"""
Utilidades para manejo de códigos de barras en el Sistema POS
Funciones auxiliares para procesamiento, validación y generación
"""
import re
from typing import Optional, Dict, List, Tuple
from datetime import datetime
import qrcode
from PIL import Image, ImageDraw
import io
import base64

from ..logging_config import get_logger
from ..exceptions import ValidationError


class BarcodeUtils:
    """Utilidades para procesamiento de códigos de barras"""
    
    # Patrones de validación por formato
    PATTERNS = {
        'EAN13': r'^\d{13}$',
        'EAN8': r'^\d{8}$',
        'UPCA': r'^\d{12}$',
        'UPCE': r'^\d{6,8}$',
        'CODE39': r'^[0-9A-Z\-\.\ \$\/\+\%]+$',  # Code 39Extended
        'CODE128': r'^[\x00-\x7F]+$',  # ASCII printable
        'I25': r'^\d{8,14}$',  # Interleaved 2 of 5
        'CODABAR': r'^[A-D][0-9\$\-\.\+\/]+[A-D]$',
        'CODE93': r'^[\x00-\x7F]+$',
        'QRCODE': r'^[\x00-\x7F]{1,2953}$',  # Max 2953 chars
        'DATAMATRIX': r'^[\x00-\xFF]+$'  # Binary data
    }
    
    def __init__(self):
        self.logger = get_logger('barcode_utils')
    
    @staticmethod
    def detect_barcode_type(barcode: str) -> Optional[str]:
        """Detectar el tipo de código de barras basado en el patrón"""
        if not barcode:
            return None
        
        barcode = barcode.strip()
        
        # Priorizar formatos más específicos
        format_checks = [
            ('EAN13', 13, r'^\d{13}$'),
            ('UPCA', 12, r'^\d{12}$'),
            ('EAN8', 8, r'^\d{8}$'),
            ('CODE39', None, r'^[0-9A-Z\-\.\ \$\/\+\%]+$'),
            ('CODE128', None, r'^[\x00-\x7F]+$'),
            ('QRCODE', None, r'^[\x00-\x7F]{1,2953}$'),
            ('I25', None, r'^\d{8,14}$'),
            ('DATAMATRIX', None, r'^[\x00-\xFF]+$')
        ]
        
        for barcode_type, length, pattern in format_checks:
            if length and len(barcode) != length:
                continue
            
            if re.match(pattern, barcode):
                return barcode_type
        
        return 'UNKNOWN'  # Tipo desconocido pero válido
    
    @staticmethod
    def validate_barcode(barcode: str, expected_type: Optional[str] = None) -> Tuple[bool, str]:
        """
        Validar código de barras
        
        Returns:
            Tuple[bool, str]: (es_válido, mensaje_error)
        """
        if not barcode:
            return False, "El código de barras está vacío"
        
        barcode = barcode.strip()
        
        if not barcode:
            return False, "El código de barras está vacío"
        
        # Detectar tipo si no se especifica
        detected_type = BarcodeUtils.detect_barcode_type(barcode)
        
        if expected_type and detected_type != expected_type:
            return False, f"Tipo incorrecto. Se esperaba {expected_type}, se detectó {detected_type}"
        
        # Validar longitud mínima
        if len(barcode) < 3:
            return False, "El código debe tener al menos 3 caracteres"
        
        # Validar caracteres
        pattern = BarcodeUtils.PATTERNS.get(detected_type)
        if pattern and not re.match(pattern, barcode):
            return False, f"Formato inválido para {detected_type}"
        
        return True, ""
    
    def validate_barcode_data(self, barcode: str, expected_type: Optional[str] = None) -> Dict[str, any]:
        """Validar datos de código de barras y retornar información detallada"""
        result = {
            'barcode': barcode,
            'is_valid': False,
            'type': None,
            'error': None,
            'length': len(barcode) if barcode else 0
        }
        
        if not barcode:
            result['error'] = "El código de barras está vacío"
            return result
        
        # Detectar tipo
        detected_type = self.detect_barcode_type(barcode)
        result['type'] = detected_type
        
        if expected_type and detected_type != expected_type:
            result['error'] = f"Tipo incorrecto. Se esperaba {expected_type}, se detectó {detected_type}"
            return result
        
        # Validar con el método existente
        is_valid, error_msg = self.validate_barcode(barcode, expected_type)
        result['is_valid'] = is_valid
        result['error'] = error_msg
        
        return result
    
    @staticmethod
    def format_barcode(barcode: str, barcode_type: str) -> str:
        """Formatear código de barras según el tipo"""
        barcode = barcode.strip()
        
        if not barcode:
            return barcode
        
        # Formateo específico por tipo
        if barcode_type in ['EAN13', 'UPCA']:
            # Solo dígitos
            return re.sub(r'[^\d]', '', barcode)
        
        elif barcode_type in ['EAN8']:
            # Solo dígitos
            return re.sub(r'[^\d]', '', barcode)
        
        elif barcode_type == 'CODE39':
            # Convertir a mayúsculas y limpiar caracteres inválidos
            barcode = barcode.upper()
            return re.sub(r'[^0-9A-Z\-\.\ \$\/\+\%]', '', barcode)
        
        elif barcode_type == 'CODE128':
            # Limpiar caracteres no ASCII
            return ''.join(char for char in barcode if ord(char) <= 127)
        
        elif barcode_type == 'QRCODE':
            # QR codes pueden ser casi cualquier cosa
            return barcode
        
        else:
            # Limpieza general
            return re.sub(r'[^\w\-\.\ \$\/\+\%]', '', barcode)
    
    @staticmethod
    def calculate_check_digit_ean13(barcode: str) -> str:
        """Calcular dígito de verificación EAN-13"""
        if len(barcode) != 12 or not barcode.isdigit():
            raise ValueError("Se requieren 12 dígitos para calcular EAN-13")
        
        # Calcular suma ponderada
        total = 0
        for i, digit in enumerate(barcode):
            if i % 2 == 0:  # Posición impar (1-based)
                total += int(digit) * 1
            else:  # Posición par (1-based)
                total += int(digit) * 3
        
        # Calcular dígito de verificación
        check_digit = (10 - (total % 10)) % 10
        return str(check_digit)
    
    @staticmethod
    def validate_check_digit_ean13(barcode: str) -> bool:
        """Validar dígito de verificación EAN-13"""
        if len(barcode) != 13 or not barcode.isdigit():
            return False
        
        data = barcode[:12]
        check_digit = barcode[12]
        calculated_check = BarcodeUtils.calculate_check_digit_ean13(data)
        
        return check_digit == calculated_check
    
    @staticmethod
    def generate_qr_code(data: str, size: int = 200, error_correction: str = 'M') -> Image.Image:
        """Generar código QR"""
        try:
            # Configurar error correction
            error_levels = {
                'L': qrcode.constants.ERROR_CORRECT_L,
                'M': qrcode.constants.ERROR_CORRECT_M,
                'Q': qrcode.constants.ERROR_CORRECT_Q,
                'H': qrcode.constants.ERROR_CORRECT_H
            }
            
            qr = qrcode.QRCode(
                version=1,
                error_correction=error_levels.get(error_correction, qrcode.constants.ERROR_CORRECT_M),
                box_size=10,
                border=4,
            )
            
            qr.add_data(data)
            qr.make(fit=True)
            
            # Crear imagen
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Redimensionar si es necesario
            if img.size != (size, size):
                img = img.resize((size, size), Image.Resampling.LANCZOS)
            
            return img
            
        except Exception as e:
            raise ValidationError(f"Error generando QR: {e}")
    
    @staticmethod
    def barcode_to_base64(image: Image.Image, format: str = 'PNG') -> str:
        """Convertir imagen de código de barras a base64"""
        try:
            buffer = io.BytesIO()
            image.save(buffer, format=format)
            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            return f"data:image/{format.lower()};base64,{image_base64}"
        except Exception as e:
            raise ValidationError(f"Error convirtiendo a base64: {e}")
    
    @staticmethod
    def parse_barcode_data(data: str) -> Dict[str, str]:
        """Parsear datos complejos de código de barras"""
        try:
            # Intentar diferentes formatos comunes
            
            # Formato: KEY:VALUE;KEY2:VALUE2
            if ';' in data and ':' in data:
                result = {}
                for pair in data.split(';'):
                    if ':' in pair:
                        key, value = pair.split(':', 1)
                        result[key.strip()] = value.strip()
                return result
            
            # Formato JSON-like
            elif data.startswith('{') and data.endswith('}'):
                import ast
                try:
                    return ast.literal_eval(data)
                except:
                    pass
            
            # Formato simple con pipes
            elif '|' in data:
                parts = data.split('|')
                if len(parts) >= 2:
                    return {
                        'code': parts[0].strip(),
                        'description': parts[1].strip(),
                        'price': parts[2].strip() if len(parts) > 2 else ''
                    }
            
            # Formato simple con comas
            elif ',' in data:
                parts = data.split(',')
                return {
                    'code': parts[0].strip(),
                    'description': parts[1].strip() if len(parts) > 1 else '',
                    'price': parts[2].strip() if len(parts) > 2 else ''
                }
            
            # Solo el código
            return {'code': data.strip()}
            
        except Exception as e:
            return {'code': data, 'error': str(e)}
    
    @staticmethod
    def generate_barcode_image(text: str, barcode_type: str = 'CODE128', width: int = 300, height: int = 100) -> Image.Image:
        """Generar imagen de código de barras (placeholder - requiere biblioteca adicional)"""
        try:
            import barcode
            
            # Crear código de barras
            if barcode_type == 'CODE128':
                code128 = barcode.get_barcode_class('code128')
                barcode_instance = code128(text, writer=barcode.ImageWriter())
            elif barcode_type == 'EAN13':
                ean13 = barcode.get_barcode_class('ean13')
                barcode_instance = ean13(text, writer=barcode.ImageWriter())
            elif barcode_type == 'CODE39':
                code39 = barcode.get_barcode_class('code39')
                barcode_instance = code39(text, writer=barcode.ImageWriter())
            else:
                # Usar CODE128 por defecto
                code128 = barcode.get_barcode_class('code128')
                barcode_instance = code128(text, writer=barcode.ImageWriter())
            
            # Generar imagen
            barcode_image = barcode_instance.render()
            
            # Redimensionar
            if barcode_image.size != (width, height):
                barcode_image = barcode_image.resize((width, height), Image.Resampling.LANCZOS)
            
            return barcode_image
            
        except ImportError:
            # Fallback: generar imagen de texto simple
            img = Image.new('RGB', (width, height), 'white')
            draw = ImageDraw.Draw(img)
            
            # Ajustar tamaño de texto
            font_size = min(20, height // 3)
            try:
                from PIL import ImageFont
                font = ImageFont.truetype("arial.ttf", font_size)
            except:
                font = ImageFont.load_default()
            
            # Dibujar texto
            text_width = font.getlength(text)
            if text_width > width - 20:
                # Dividir texto si es muy largo
                text = text[:int((width - 40) / (text_width / len(text)))]
            
            x = (width - font.getlength(text)) // 2
            y = (height - font_size) // 2
            
            draw.text((x, y), text, fill='black', font=font)
            
            return img
    
    @staticmethod
    def sanitize_barcode_input(barcode: str) -> str:
        """Sanitizar entrada de código de barras"""
        if not barcode:
            return ""
        
        # Eliminar espacios en blanco extras
        barcode = barcode.strip()
        
        # Eliminar caracteres de control
        barcode = ''.join(char for char in barcode if ord(char) >= 32)
        
        # Limitar longitud
        if len(barcode) > 100:
            barcode = barcode[:100]
        
        return barcode
    
    @staticmethod
    def get_barcode_info(barcode: str) -> Dict[str, any]:
        """Obtener información detallada sobre un código de barras"""
        barcode_type = BarcodeUtils.detect_barcode_type(barcode)
        is_valid, error_msg = BarcodeUtils.validate_barcode(barcode, barcode_type)
        
        info = {
            'barcode': barcode,
            'type': barcode_type,
            'length': len(barcode),
            'is_valid': is_valid,
            'error_message': error_msg,
            'format_description': BarcodeUtils._get_format_description(barcode_type)
        }
        
        # Información específica por tipo
        if barcode_type == 'EAN13':
            info['has_check_digit'] = True
            info['check_digit_valid'] = BarcodeUtils.validate_check_digit_ean13(barcode)
            if is_valid:
                info['country_code'] = barcode[:3]
                info['manufacturer_code'] = barcode[3:7]
                info['product_code'] = barcode[7:12]
        
        elif barcode_type in ['UPCA', 'EAN8']:
            info['has_check_digit'] = True
            info['system_number'] = barcode[0] if barcode_type == 'UPCA' else None
        
        return info
    
    @staticmethod
    def _get_format_description(barcode_type: str) -> str:
        """Obtener descripción del formato"""
        descriptions = {
            'EAN13': 'European Article Number 13 - 13 dígitos, usado en retail global',
            'EAN8': 'European Article Number 8 - 8 dígitos, para productos pequeños',
            'UPCA': 'Universal Product Code A - 12 dígitos, usado en EE.UU. y Canadá',
            'UPCE': 'Universal Product Code E - 6-8 dígitos, versión corta de UPC-A',
            'CODE39': 'Code 39 - Alfanumérico, widely usado en logística y manufactura',
            'CODE128': 'Code 128 - ASCII completo, alta densidad, muy versátil',
            'I25': 'Interleaved 2 of 5 - Solo dígitos, par, usado en warehouse',
            'QRCODE': 'Quick Response - 2D, puede almacenar varios tipos de datos',
            'DATAMATRIX': 'Data Matrix - 2D, alta densidad, tamaño pequeño',
            'UNKNOWN': 'Formato no reconocido o genérico'
        }
        return descriptions.get(barcode_type, 'Formato desconocido')


class BarcodePrinter:
    """Utilidades para impresión de etiquetas de códigos de barras"""
    
    def __init__(self):
        self.logger = get_logger('barcode_printer')
    
    def generate_label(self, product_data: Dict, barcode_type: str = 'CODE128') -> Image.Image:
        """Generar etiqueta completa de producto con código de barras"""
        try:
            # Crear imagen base
            width, height = 400, 200
            label_img = Image.new('RGB', (width, height), 'white')
            draw = ImageDraw.Draw(label_img)
            
            # Datos del producto
            name = product_data.get('nombre', 'Producto sin nombre')[:30]
            price = product_data.get('precio', 0.0)
            barcode_data = product_data.get('codigo_barras', '123456789')
            
            # Generar código de barras
            barcode_img = BarcodeUtils.generate_barcode_image(
                barcode_data, 
                barcode_type, 
                width=350, 
                height=60
            )
            
            # Dibujar elementos en la etiqueta
            try:
                from PIL import ImageFont
                title_font = ImageFont.truetype("arial.ttf", 16)
                price_font = ImageFont.truetype("arial.ttf", 14, "bold")
                small_font = ImageFont.truetype("arial.ttf", 10)
            except:
                title_font = ImageFont.load_default()
                price_font = ImageFont.load_default()
                small_font = ImageFont.load_default()
            
            # Nombre del producto
            draw.text((20, 10), name, fill='black', font=title_font)
            
            # Precio
            draw.text((20, 35), f"${price:.2f}", fill='green', font=price_font)
            
            # Código de barras
            label_img.paste(barcode_img, (25, 60))
            
            # Texto del código
            draw.text((25, 125), barcode_data, fill='black', font=small_font)
            
            # Información adicional
            if 'stock' in product_data:
                draw.text((25, 145), f"Stock: {product_data['stock']}", fill='gray', font=small_font)
            
            if 'categoria' in product_data:
                draw.text((25, 160), f"Cat: {product_data['categoria'][:15]}", fill='gray', font=small_font)
            
            return label_img
            
        except Exception as e:
            self.logger.error(f"Error generando etiqueta: {e}")
            raise ValidationError(f"No se pudo generar la etiqueta: {e}")
    
    def generate_multiple_labels(self, products: List[Dict], barcode_type: str = 'CODE128', 
                               labels_per_row: int = 2, labels_per_col: int = 2) -> Image.Image:
        """Generar múltiples etiquetas en una sola imagen"""
        try:
            label_size = (400, 200)
            margin = 10
            
            # Calcular tamaño total
            cols = min(labels_per_row, len(products))
            rows = (len(products) + cols - 1) // cols
            
            total_width = cols * label_size[0] + (cols + 1) * margin
            total_height = rows * label_size[1] + (rows + 1) * margin
            
            # Crear imagen base
            sheet_img = Image.new('RGB', (total_width, total_height), 'white')
            
            # Generar y colocar etiquetas
            for i, product in enumerate(products):
                row = i // cols
                col = i % cols
                
                x = col * (label_size[0] + margin) + margin
                y = row * (label_size[1] + margin) + margin
                
                label_img = self.generate_label(product, barcode_type)
                sheet_img.paste(label_img, (x, y))
            
            return sheet_img
            
        except Exception as e:
            self.logger.error(f"Error generando múltiples etiquetas: {e}")
            raise ValidationError(f"No se pudieron generar las etiquetas: {e}")


# Instancia global
barcode_utils = BarcodeUtils()
barcode_printer = BarcodePrinter()