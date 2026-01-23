"""
Servicio de Detección de Dispositivos de Entrada para Escáneres HID
Soporta detección de lectores de códigos de barras USB/infrarrojos que se comportan como teclados
"""
import threading
import time
import queue
from typing import Optional, Dict, List, Callable, Set
from dataclasses import dataclass
import tkinter as tk
from pynput import keyboard, mouse
import re
import logging

from ..exceptions import POSError
from ..logging_config import get_logger


@dataclass
class ScannerDevice:
    """Información de un dispositivo escáner detectado"""
    device_id: str
    name: str
    type: str  # 'camera', 'keyboard_hid', 'unknown'
    status: str  # 'connected', 'disconnected'
    last_activity: float
    confidence: float  # 0.0 a 1.0


class InputDeviceService:
    """Servicio para detección y manejo de dispositivos de entrada"""
    
    # Patrones típicos de códigos de barras
    BARCODE_PATTERNS = [
        r'^\d{8,14}$',  # EAN-8, EAN-13, UPC
        r'^[A-Z0-9]{1,30}$',  # Code 39, Code 128
        r'^\d{1,30}$'  # Solo números
    ]
    
    def __init__(self):
        self.logger = get_logger('input_device_service')
        self._running = False
        self._thread = None
        self._listeners = []
        
        # Dispositivos detectados
        self._detected_devices: Dict[str, ScannerDevice] = {}
        self._device_callbacks: List[Callable] = []
        
        # Estado para detección de lectores HID
        self._key_buffer = []
        self._last_key_time = 0
        self._typing_threshold = 0.1  # segundos entre teclas para considerarlo escáner
        self._buffer_timeout = 1.0  # segundos para limpiar buffer
        
        # Control de detección
        self._detection_mode = 'auto'  # 'auto', 'camera', 'keyboard'
        self._keyboard_listener = None
        
    def add_device_callback(self, callback: Callable[[ScannerDevice], None]):
        """Agregar callback para detección de dispositivos"""
        self._device_callbacks.append(callback)
    
    def start_detection(self, mode: str = 'auto'):
        """Iniciar detección de dispositivos"""
        if self._running:
            self.logger.warning("Detección ya está en ejecución")
            return
        
        self._detection_mode = mode
        self._running = True
        self._thread = threading.Thread(target=self._detection_loop, daemon=True)
        self._thread.start()
        
        self.logger.info(f"Detección iniciada en modo: {mode}")
    
    def stop_detection(self):
        """Detener detección de dispositivos"""
        self._running = False
        if self._keyboard_listener:
            self._keyboard_listener.stop()
        
        if self._thread:
            self._thread.join(timeout=2.0)
        
        self.logger.info("Detección detenida")
    
    def get_available_devices(self) -> List[ScannerDevice]:
        """Obtener lista de dispositivos detectados"""
        return list(self._detected_devices.values())
    
    def set_detection_mode(self, mode: str):
        """Cambiar modo de detección"""
        if mode not in ['auto', 'camera', 'keyboard']:
            raise ValueError(f"Modo no válido: {mode}")
        
        self._detection_mode = mode
        self.logger.info(f"Modo de detección cambiado a: {mode}")
    
    def _detection_loop(self):
        """Bucle principal de detección"""
        try:
            # Iniciar detección de cámara
            if self._detection_mode in ['auto', 'camera']:
                self._detect_camera_devices()
            
            # Iniciar detección de teclado HID
            if self._detection_mode in ['auto', 'keyboard']:
                self._start_keyboard_detection()
            
            # Bucle de mantenimiento
            while self._running:
                self._cleanup_inactive_devices()
                time.sleep(1.0)
                
        except Exception as e:
            self.logger.error(f"Error en bucle de detección: {e}")
    
    def _detect_camera_devices(self):
        """Detectar dispositivos de cámara"""
        try:
            import cv2
            
            # Probar cámaras disponibles (índices 0-9)
            for index in range(10):
                cap = cv2.VideoCapture(index)
                if cap.isOpened():
                    cap.release()
                    
                    device = ScannerDevice(
                        device_id=f"camera_{index}",
                        name=f"Cámara Web {index}",
                        type='camera',
                        status='connected',
                        last_activity=time.time(),
                        confidence=0.9 if index == 0 else 0.7
                    )
                    
                    self._register_device(device)
                    self.logger.info(f"Cámara detectada: {device.name}")
                    break  # Usar primera cámara disponible
                    
        except ImportError:
            self.logger.warning("OpenCV no disponible para detección de cámaras")
        except Exception as e:
            self.logger.error(f"Error detectando cámaras: {e}")
    
    def _start_keyboard_detection(self):
        """Iniciar detección de lectores de teclado HID"""
        try:
            def on_key_press(key):
                """Manejar evento de tecla presionada"""
                current_time = time.time()
                
                # Ignorar teclas de control
                if key in [keyboard.Key.enter, keyboard.Key.backspace, keyboard.Key.tab]:
                    if key == keyboard.Key.enter and len(self._key_buffer) > 0:
                        self._process_scanned_input()
                    return
                
                try:
                    # Convertir tecla a caracter
                    if hasattr(key, 'char') and key.char:
                        time_diff = current_time - self._last_key_time
                        
                        # Detectar patrón de escáner (teclas rápidas y consistentes)
                        if len(self._key_buffer) > 0 and time_diff > self._typing_threshold:
                            # Demasiado tiempo entre teclas, probablemente es escritura manual
                            self._key_buffer.clear()
                        
                        self._key_buffer.append(key.char)
                        self._last_key_time = current_time
                        
                        # Auto-procesar si hay suficientes caracteres
                        if len(self._key_buffer) > 20:  # Límite para evitar buffers muy largos
                            self._process_scanned_input()
                            
                except AttributeError:
                    # Teclas especiales sin char (Shift, Ctrl, etc.)
                    pass
            
            def on_key_release(key):
                """Manejar evento de tecla liberada"""
                pass
            
            # Iniciar listener en hilo separado
            self._keyboard_listener = keyboard.Listener(
                on_press=on_key_press,
                on_release=on_key_release
            )
            self._keyboard_listener.start()
            
            self.logger.info("Detección de teclado HID iniciada")
            
        except Exception as e:
            self.logger.error(f"Error iniciando detección de teclado: {e}")
    
    def _process_scanned_input(self):
        """Procesar entrada escaneada del teclado"""
        if not self._key_buffer:
            return
        
        scanned_text = ''.join(self._key_buffer)
        current_time = time.time()
        
        # Verificar si parece un código de barras
        is_barcode = self._is_barcode_pattern(scanned_text)
        
        if is_barcode:
            # Registrar dispositivo escáner
            device = ScannerDevice(
                device_id="keyboard_scanner",
                name="Escáner USB/Infrarrojo",
                type='keyboard_hid',
                status='connected',
                last_activity=current_time,
                confidence=0.85
            )
            
            self._register_device(device)
            self.logger.info(f"Escáner HID detectado: {scanned_text}")
            
            # Limpiar buffer después de procesar
            self._key_buffer.clear()
        else:
            # No parece código de barras, limpiar buffer después de un timeout
            if current_time - self._last_key_time > self._buffer_timeout:
                self._key_buffer.clear()
    
    def _is_barcode_pattern(self, text: str) -> bool:
        """Verificar si el texto sigue patrones de código de barras"""
        text = text.strip()
        
        # Longitud típica de códigos de barras
        if len(text) < 8 or len(text) > 30:
            return False
        
        # Verificar patrones
        for pattern in self.BARCODE_PATTERNS:
            if re.match(pattern, text):
                return True
        
        return False
    
    def _register_device(self, device: ScannerDevice):
        """Registrar nuevo dispositivo detectado"""
        existing = self._detected_devices.get(device.device_id)
        
        if existing:
            # Actualizar dispositivo existente
            existing.status = device.status
            existing.last_activity = device.last_activity
            existing.confidence = max(existing.confidence, device.confidence)
        else:
            # Nuevo dispositivo
            self._detected_devices[device.device_id] = device
            
            # Notificar callbacks
            for callback in self._device_callbacks:
                try:
                    callback(device)
                except Exception as e:
                    self.logger.error(f"Error en callback de dispositivo: {e}")
    
    def _cleanup_inactive_devices(self):
        """Limpiar dispositivos inactivos"""
        current_time = time.time()
        inactive_devices = []
        
        for device_id, device in self._detected_devices.items():
            # Considerar inactivo si no hay actividad por 30 segundos
            if current_time - device.last_activity > 30:
                device.status = 'disconnected'
                if device.type == 'keyboard_hid' and current_time - device.last_activity > 60:
                    inactive_devices.append(device_id)
        
        # Eliminar dispositivos muy inactivos (excepto cámara)
        for device_id in inactive_devices:
            device = self._detected_devices.pop(device_id, None)
            if device:
                self.logger.info(f"Dispositivo eliminado por inactividad: {device.name}")
    
    def test_keyboard_scanner(self) -> bool:
        """Probar si hay un lector de teclado conectado"""
        print("Prueba de escáner de teclado:")
        print("1. Apunte un código de barras con su lector USB/infrarrojo")
        print("2. El sistema detectará automáticamente el dispositivo")
        print("3. Presione ESC para cancelar la prueba")
        
        detected_scans = []
        
        def on_key_press(key):
            try:
                if hasattr(key, 'char') and key.char:
                    detected_scans.append(key.char)
                    
                    if len(detected_scans) > 10:  # Detectar patrón
                        scanned_text = ''.join(detected_scans[-20:])  # Últimos 20 caracteres
                        if self._is_barcode_pattern(scanned_text):
                            print(f"✅ Escáner detectado! Código: {scanned_text}")
                            return False  # Detener listener
            except:
                pass
            
            if key == keyboard.Key.esc:
                print("❌ Prueba cancelada")
                return False
        
        listener = keyboard.Listener(on_press=on_key_press)
        listener.start()
        
        # Esperar detección o timeout
        start_time = time.time()
        while listener.is_alive() and time.time() - start_time < 30:
            time.sleep(0.1)
        
        listener.stop()
        return len(detected_scans) > 10


# Instancia global para el servicio
input_device_service = InputDeviceService()