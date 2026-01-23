"""
Servicio de Lector de Código de Barras para Sistema POS
Soporta múltiples formatos: EAN-13, EAN-8, UPC-A, UPC-E, Code 128, Code 39, QR, DataMatrix
"""
import cv2
import numpy as np
from pyzbar import pyzbar
from PIL import Image, ImageTk
import threading
import queue
import time
from typing import Optional, Dict, List, Callable, Tuple
from dataclasses import dataclass
import logging

from ..exceptions import POSError, ValidationError
from ..logging_config import get_logger
from .input_device_service import input_device_service, ScannerDevice


@dataclass
class BarcodeScanResult:
    """Resultado de un escaneo de código de barras"""
    barcode_type: str
    data: str
    quality: float  # 0.0 a 1.0
    timestamp: float
    image: Optional[np.ndarray] = None
    bbox: Optional[Tuple[int, int, int, int]] = None  # x, y, w, h


class BarcodeReaderService:
    """Servicio principal para lectura de códigos de barras"""
    
    # Formatos soportados
    SUPPORTED_FORMATS = [
        'EAN13', 'EAN8', 'UPCA', 'UPCE', 
        'CODE128', 'CODE39', 'CODE93',
        'I25', 'QRCODE', 'DATAMATRIX'
    ]
    
    # Calidades mínimas por formato
    MIN_QUALITY = {
        'EAN13': 0.7,
        'EAN8': 0.6,
        'UPCA': 0.7,
        'UPCE': 0.6,
        'CODE128': 0.8,
        'CODE39': 0.6,
        'CODE93': 0.7,
        'I25': 0.6,
        'QRCODE': 0.5,
        'DATAMATRIX': 0.5
    }
    
    def __init__(self):
        self.logger = get_logger('barcode_reader')
        self._camera = None
        self._running = False
        self._thread = None
        self._result_queue = queue.Queue(maxsize=100)
        self._callbacks = []
        self._last_scanned = {}  # Cambiado a diccionario para poder usar .items()
        self._scan_cooldown = 1.0  # segundos entre escaneos del mismo código
        
        # Configuración de cámara
        self._camera_index = 0
        self._resolution = (640, 480)
        self._fps = 30
        
        # Configuración de procesamiento
        self._enable_preprocessing = True
        self._enable_postprocessing = True
        
        # Modo de escaneo
        self._scan_mode = 'auto'  # 'auto', 'camera', 'keyboard'
        self._current_devices = []
        self._preferred_device = None
        
        # Servicio de dispositivos de entrada
        self._input_service = input_device_service
        self._input_service.add_device_callback(self._on_device_detected)
        
        # Estadísticas
        self._stats = {
            'total_scans': 0,
            'successful_scans': 0,
            'failed_scans': 0,
            'formats_detected': {},
            'scan_mode': 'auto',
            'device_type': 'none'
        }
    
    def set_scan_mode(self, mode: str = 'auto'):
        """Configurar modo de escaneo"""
        if mode not in ['auto', 'camera', 'keyboard']:
            raise ValueError(f"Modo no válido: {mode}")
        
        self._scan_mode = mode
        self._stats['scan_mode'] = mode
        self.logger.info(f"Modo de escaneo configurado: {mode}")
        
        # Actualizar servicio de entrada si es necesario
        if hasattr(self, '_input_service'):
            self._input_service.set_detection_mode(mode)

    def set_camera_config(self, camera_index: int = 0, resolution: Tuple[int, int] = (640, 480), fps: int = 30):
        """Configurar parámetros de cámara"""
        self._camera_index = camera_index
        self._resolution = resolution
        self._fps = fps
        self.logger.info(f"Cámara configurada: index={camera_index}, resolution={resolution}, fps={fps}")
    
    def get_available_devices(self) -> List[ScannerDevice]:
        """Obtener lista de dispositivos disponibles"""
        return self._input_service.get_available_devices()
    
    def _on_device_detected(self, device: ScannerDevice):
        """Manejar detección de nuevo dispositivo"""
        self._current_devices.append(device)
        
        # Seleccionar automáticamente dispositivo preferido en modo auto
        if self._scan_mode == 'auto' and not self._preferred_device:
            if device.type == 'keyboard_hid':
                self._preferred_device = device
                self._stats['device_type'] = 'keyboard_hid'
                self.logger.info(f"Dispositivo preferido seleccionado: {device.name}")
            elif device.type == 'camera' and not self._preferred_device:
                self._preferred_device = device
                self._stats['device_type'] = 'camera'
                self.logger.info(f"Dispositivo preferido seleccionado: {device.name}")
    
    def add_callback(self, callback: Callable[[BarcodeScanResult], None]):
        """Agregar callback para cuando se detecta un código"""
        self._callbacks.append(callback)
    
    def remove_callback(self, callback: Callable[[BarcodeScanResult], None]):
        """Remover callback"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)
    
    def initialize_camera(self) -> bool:
        """Inicializar cámara"""
        try:
            self._camera = cv2.VideoCapture(self._camera_index)
            
            if not self._camera.isOpened():
                raise POSError("No se puede abrir la cámara")
            
            # Configurar resolución y FPS
            self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, self._resolution[0])
            self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self._resolution[1])
            self._camera.set(cv2.CAP_PROP_FPS, self._fps)
            
            # Esperar a que la cámara se estabilice
            time.sleep(0.5)
            
            # Verificar que realmente captura frames
            ret, frame = self._camera.read()
            if not ret or frame is None:
                raise POSError("La cámara no está capturando frames")
            
            self.logger.info("Cámara inicializada exitosamente")
            return True
            
        except Exception as e:
            self.logger.error(f"Error inicializando cámara: {e}")
            self._cleanup_camera()
            return False
    
    def _cleanup_camera(self):
        """Limpiar recursos de cámara"""
        if self._camera:
            self._camera.release()
            self._camera = None
            self.logger.info("Recursos de cámara liberados")
    
    def _preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """Preprocesamiento del frame para mejorar detección"""
        if not self._enable_preprocessing:
            return frame
        
        # Convertir a escala de grises
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Mejorar contraste
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        
        # Reducir ruido
        denoised = cv2.fastNlMeansDenoising(enhanced, None, h=10)
        
        # Sharpening
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened = cv2.filter2D(denoised, -1, kernel)
        
        return sharpened
    
    def _detect_barcodes(self, frame: np.ndarray) -> List[BarcodeScanResult]:
        """Detectar códigos de barras en el frame"""
        results = []
        
        try:
            # Preprocesar frame
            processed_frame = self._preprocess_frame(frame)
            
            # Detectar códigos con pyzbar
            barcodes = pyzbar.decode(processed_frame)
            
            for barcode in barcodes:
                # Extraer datos
                barcode_data = barcode.data.decode('utf-8')
                barcode_type = barcode.type
                
                # Calcular calidad (basado en la calidad del bounding box)
                quality = self._calculate_quality(barcode)
                
                # Filtrar por calidad mínima
                min_quality = self.MIN_QUALITY.get(barcode_type, 0.5)
                if quality < min_quality:
                    self.logger.debug(f"Código {barcode_type} descartado por baja calidad: {quality}")
                    continue
                
                # Obtener bounding box
                (x, y, w, h) = barcode.rect
                
                # Crear resultado
                result = BarcodeScanResult(
                    barcode_type=barcode_type,
                    data=barcode_data,
                    quality=quality,
                    timestamp=time.time(),
                    image=frame.copy(),
                    bbox=(x, y, w, h)
                )
                
                results.append(result)
                
                # Actualizar estadísticas
                self._update_stats(barcode_type, True)
            
            if not barcodes:
                self._update_stats(None, False)
            
        except Exception as e:
            self.logger.error(f"Error detectando códigos: {e}")
            self._update_stats(None, False)
        
        return results
    
    def _calculate_quality(self, barcode) -> float:
        """Calcular calidad de la detección del código"""
        try:
            # Factores de calidad
            factors = []
            
            # 1. Calidad del propio código (si está disponible)
            if hasattr(barcode, 'quality'):
                factors.append(barcode.quality / 100.0)
            
            # 2. Relación de aspecto del bounding box
            (x, y, w, h) = barcode.rect
            if h > 0:
                aspect_ratio = w / h
                # Relaciones ideales varían por formato
                if barcode.type in ['EAN13', 'UPCA']:
                    ideal_ratio = 3.0  # ~3:1 para EAN13/UPCA
                elif barcode.type in ['EAN8', 'UPCE']:
                    ideal_ratio = 2.0  # ~2:1 para EAN8/UPCE
                elif barcode.type == 'QRCODE':
                    ideal_ratio = 1.0  # Cuadrado para QR
                else:
                    ideal_ratio = 2.5  # Promedio general
                
                aspect_quality = max(0, 1 - abs(aspect_ratio - ideal_ratio) / ideal_ratio)
                factors.append(aspect_quality)
            
            # 3. Tamaño del bounding box (mayor = mejor calidad)
            area = w * h
            frame_area = self._resolution[0] * self._resolution[1]
            size_quality = min(1.0, area / (frame_area * 0.01))  # Al menos 1% del frame
            factors.append(size_quality)
            
            # Calcular calidad promedio
            return sum(factors) / len(factors) if factors else 0.5
            
        except Exception:
            return 0.5  # Calidad por defecto
    
    def _update_stats(self, barcode_type: Optional[str], success: bool):
        """Actualizar estadísticas"""
        self._stats['total_scans'] += 1
        
        if success:
            self._stats['successful_scans'] += 1
            if barcode_type:
                if barcode_type not in self._stats['formats_detected']:
                    self._stats['formats_detected'][barcode_type] = 0
                self._stats['formats_detected'][barcode_type] += 1
        else:
            self._stats['failed_scans'] += 1
    
    def _process_frame(self):
        """Procesar un frame de la cámara"""
        ret, frame = self._camera.read()
        if not ret or frame is None:
            return None
        
        # Detectar códigos
        results = self._detect_barcodes(frame)
        
        # Procesar resultados
        for result in results:
            # Filtrar duplicados por cooldown
            if self._is_duplicate(result):
                continue
            
            # Marcar como escaneado recientemente
            self._mark_as_scanned(result)
            
            # Poner en cola
            try:
                self._result_queue.put_nowait(result)
            except queue.Full:
                self.logger.warning("Cola de resultados llena, descartando resultado")
                continue
            
            # Ejecutar callbacks
            for callback in self._callbacks:
                try:
                    callback(result)
                except Exception as e:
                    self.logger.error(f"Error en callback de código de barras: {e}")
        
        return frame
    
    def _is_duplicate(self, result: BarcodeScanResult) -> bool:
        """Verificar si el resultado es un duplicado reciente"""
        scan_key = f"{result.barcode_type}:{result.data}"
        current_time = time.time()
        
        # Limpiar escaneos antiguos
        self._last_scanned = {
            key: timestamp for key, timestamp in self._last_scanned.items()
            if current_time - timestamp < self._scan_cooldown
        }
        
        # Verificar si ya fue escaneado recientemente
        return scan_key in self._last_scanned
    
    def _mark_as_scanned(self, result: BarcodeScanResult):
        """Marcar resultado como escaneado"""
        scan_key = f"{result.barcode_type}:{result.data}"
        self._last_scanned[scan_key] = time.time()
    
    def _capture_loop(self):
        """Bucle principal de captura"""
        self.logger.info("Iniciando bucle de captura de cámara")
        
        while self._running:
            try:
                frame = self._process_frame()
                
                # Pequeña pausa para no sobrecargar la CPU
                time.sleep(1.0 / self._fps)
                
            except Exception as e:
                self.logger.error(f"Error en bucle de captura: {e}")
                time.sleep(0.1)  # Pausa más larga si hay error
        
        self.logger.info("Bucle de captura detenido")
    
    def _keyboard_monitor_loop(self):
        """Bucle de monitoreo para escáneres de teclado"""
        self.logger.info("Iniciando monitoreo de escáner HID")
        
        # Agregar callback para capturar códigos del teclado
        def on_keyboard_scan(barcode_data: str):
            """Procesar código escaneado desde teclado"""
            try:
                # Crear resultado de escaneo
                result = BarcodeScanResult(
                    barcode_type='UNKNOWN',  # Los escáneres HID no detectan tipo
                    data=barcode_data.strip(),
                    quality=0.95,  # Alta confianza para escáneres dedicados
                    timestamp=time.time(),
                    bbox=None,  # No hay información visual
                    image=None
                )
                
                # Procesar resultado
                if not self._is_duplicate(result):
                    self._process_scan_result(result)
                    self._mark_as_scanned(result)
                    
            except Exception as e:
                self.logger.error(f"Error procesando escaneo de teclado: {e}")
        
        # Conectar al servicio de entrada (esto se hará mediante eventos)
        # Por ahora, simulamos con un bucle de espera
        # En la implementación real, esto se conectaría a los eventos del InputDeviceService
        last_check = time.time()
        
        while self._running:
            try:
                # Verificar si hay nuevos escaneos procesados
                time.sleep(0.1)  # Reducir uso de CPU
                
                # Aquí se integraría con el InputDeviceService
                # Por ahora, mantenemos el bucle activo
                
            except Exception as e:
                self.logger.error(f"Error en bucle de monitoreo de teclado: {e}")
                time.sleep(0.1)
        
        self.logger.info("Bucle de monitoreo de teclado detenido")
    
    def _process_scan_result(self, result: BarcodeScanResult):
        """Procesar resultado de escaneo (para uso interno)"""
        # Agregar a la cola de resultados
        try:
            self._result_queue.put_nowait(result)
        except queue.Full:
            self.logger.warning("Cola de resultados llena, ignorando escaneo")
        
        # Notificar callbacks
        for callback in self._callbacks:
            try:
                callback(result)
            except Exception as e:
                self.logger.error(f"Error en callback de código de barras: {e}")
        
        # Actualizar estadísticas
        self._stats['total_scans'] += 1
        self._stats['successful_scans'] += 1
        
        # Actualizar formatos detectados
        barcode_type = result.barcode_type
        if barcode_type not in self._stats['formats_detected']:
            self._stats['formats_detected'][barcode_type] = 0
        self._stats['formats_detected'][barcode_type] += 1
    
    def start_scanning(self) -> bool:
        """Iniciar escaneo continuo"""
        if self._running:
            self.logger.warning("El escaneo ya está en ejecución")
            return True
        
        # Iniciar detección de dispositivos
        self._input_service.start_detection(self._scan_mode)
        
        # Determinar método de escaneo basado en modo y dispositivos disponibles
        if self._scan_mode == 'auto':
            # Esperar un poco para detectar dispositivos
            time.sleep(1.0)
            devices = self._input_service.get_available_devices()
            
            # Preferir lectores HID sobre cámara
            hid_devices = [d for d in devices if d.type == 'keyboard_hid']
            camera_devices = [d for d in devices if d.type == 'camera']
            
            if hid_devices:
                self._preferred_device = hid_devices[0]
                self._stats['device_type'] = 'keyboard_hid'
                self.logger.info(f"Usando escáner HID: {self._preferred_device.name}")
                # Los escáneres HID no necesitan inicialización de cámara
            elif camera_devices:
                self._preferred_device = camera_devices[0]
                self._stats['device_type'] = 'camera'
                self.logger.info(f"Usando cámara: {self._preferred_device.name}")
                if not self.initialize_camera():
                    return False
            else:
                # Último recurso: intentar cámara
                self._stats['device_type'] = 'camera'
                if not self.initialize_camera():
                    return False
                    
        elif self._scan_mode == 'camera':
            self._stats['device_type'] = 'camera'
            if not self.initialize_camera():
                return False
                
        elif self._scan_mode == 'keyboard':
            self._stats['device_type'] = 'keyboard_hid'
            # Los escáneres de teclado funcionan sin inicialización de cámara
        
        self._running = True
        
        # Iniciar bucle apropiado según dispositivo
        if self._stats['device_type'] == 'camera':
            self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        else:
            # Para escáneres HID, solo monitorear estado
            self._thread = threading.Thread(target=self._keyboard_monitor_loop, daemon=True)
        
        self._thread.start()
        
        self.logger.info("Escaneo de códigos de barras iniciado")
        return True
    
    def stop_scanning(self):
        """Detener escaneo"""
        if not self._running:
            return
        
        self._running = False
        
        # Detener servicio de entrada
        if hasattr(self, '_input_service'):
            self._input_service.stop_detection()
        
        # Limpiar cámara solo si se está usando
        if self._stats.get('device_type') == 'camera':
            self._cleanup_camera()
        
        if self._thread:
            self._thread.join(timeout=2.0)
        
        self.logger.info("Escaneo de códigos de barras detenido")
    
    def get_latest_result(self, timeout: float = 0.0) -> Optional[BarcodeScanResult]:
        """Obtener el último resultado escaneado"""
        try:
            if timeout > 0:
                return self._result_queue.get(timeout=timeout)
            else:
                return self._result_queue.get_nowait()
        except queue.Empty:
            return None
    
    def get_all_pending_results(self) -> List[BarcodeScanResult]:
        """Obtener todos los resultados pendientes"""
        results = []
        while not self._result_queue.empty():
            try:
                results.append(self._result_queue.get_nowait())
            except queue.Empty:
                break
        return results
    
    def get_stats(self) -> Dict:
        """Obtener estadísticas de escaneo"""
        stats = self._stats.copy()
        
        # Calcular tasas de éxito
        if stats['total_scans'] > 0:
            stats['success_rate'] = stats['successful_scans'] / stats['total_scans']
            stats['failure_rate'] = stats['failed_scans'] / stats['total_scans']
        else:
            stats['success_rate'] = 0.0
            stats['failure_rate'] = 0.0
        
        # Agregar información de estado
        stats['is_running'] = self._running
        stats['camera_connected'] = self._camera is not None and self._camera.isOpened()
        stats['pending_results'] = self._result_queue.qsize()
        
        return stats
    
    def reset_stats(self):
        """Reiniciar estadísticas"""
        self._stats = {
            'total_scans': 0,
            'successful_scans': 0,
            'failed_scans': 0,
            'formats_detected': {}
        }
        self.logger.info("Estadísticas reiniciadas")
    
    @staticmethod
    def validate_barcode_data(data: str, expected_format: Optional[str] = None) -> bool:
        """Validar formato de datos del código de barras"""
        if not data or not data.strip():
            return False
        
        data = data.strip()
        
        if not expected_format:
            # Validación genérica
            return len(data) >= 3 and data.replace('-', '').replace('_', '').isalnum()
        
        # Validación específica por formato
        validators = {
            'EAN13': lambda x: len(x) == 13 and x.isdigit(),
            'EAN8': lambda x: len(x) == 8 and x.isdigit(),
            'UPCA': lambda x: len(x) == 12 and x.isdigit(),
            'UPCE': lambda x: len(x) in [6, 7, 8] and x.isdigit(),
            'CODE39': lambda x: all(c in '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-. $/+%$$' for c in x.upper()),
            'CODE128': lambda x: len(x) >= 1,  # Code 128 puede ser casi cualquier cosa
            'I25': lambda x: len(x) % 2 == 0 and x.isdigit(),
        }
        
        validator = validators.get(expected_format)
        if validator:
            return validator(data)
        
        return True  # Formato desconocido, aceptar por defecto
    
    def set_scan_cooldown(self, seconds: float):
        """Establecer tiempo de espera entre escaneos del mismo código"""
        if seconds < 0:
            raise ValidationError("El cooldown debe ser mayor o igual a 0")
        
        self._scan_cooldown = seconds
        self.logger.info(f"Cooldown de escaneo establecido a {seconds} segundos")
    
    def enable_preprocessing(self, enabled: bool):
        """Habilitar/deshabilitar preprocesamiento"""
        self._enable_preprocessing = enabled
        self.logger.info(f"Preprocesamiento {'habilitado' if enabled else 'deshabilitado'}")
    
    def enable_postprocessing(self, enabled: bool):
        """Habilitar/deshabilitar postprocesamiento"""
        self._enable_postprocessing = enabled
        self.logger.info(f"Postprocesamiento {'habilitado' if enabled else 'deshabilitado'}")
    
    def __del__(self):
        """Destructor para limpiar recursos"""
        self.stop_scanning()


# Instancia global del servicio
barcode_reader_service = BarcodeReaderService()