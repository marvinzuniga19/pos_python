import os
import subprocess
import shutil
from datetime import datetime, timedelta
import schedule
import time
from typing import List, Optional
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import BACKUP_DIR

class BackupManager:
    def __init__(self):
        self.backup_dir = BACKUP_DIR
        self.db_path = os.path.join(os.path.dirname(__file__), '..', 'pos_system.db')
        os.makedirs(self.backup_dir, exist_ok=True)
        os.makedirs(os.path.join(self.backup_dir, 'diarios'), exist_ok=True)
        os.makedirs(os.path.join(self.backup_dir, 'semanales'), exist_ok=True)
        os.makedirs(os.path.join(self.backup_dir, 'manuales'), exist_ok=True)
    
    def create_full_backup(self, backup_type: str = 'manual') -> str:
        """Crear backup completo de la base de datos SQLite"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if backup_type == 'daily':
            filename = f"backup_diario_{timestamp}.db"
            filepath = os.path.join(self.backup_dir, 'diarios', filename)
        elif backup_type == 'weekly':
            filename = f"backup_semanal_{timestamp}.db"
            filepath = os.path.join(self.backup_dir, 'semanales', filename)
        else:  # manual
            filename = f"backup_manual_{timestamp}.db"
            filepath = os.path.join(self.backup_dir, 'manuales', filename)
        
        try:
            # Copiar archivo SQLite
            shutil.copy2(self.db_path, filepath)
            
            # Comprimir con gzip
            compressed_filepath = f"{filepath}.gz"
            with open(filepath, 'rb') as f_in:
                import gzip
                with gzip.open(compressed_filepath, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Eliminar archivo original sin comprimir
            os.remove(filepath)
            
            print(f"✅ Backup creado exitosamente: {compressed_filepath}")
            return compressed_filepath
                
        except Exception as e:
            print(f"❌ Error creando backup: {str(e)}")
            return None
    
    def restore_backup(self, backup_file: str) -> bool:
        """Restaurar base de datos desde backup"""
        if not os.path.exists(backup_file):
            print(f"❌ Archivo de backup no encontrado: {backup_file}")
            return False
        
        try:
            # Confirmar restauración
            confirm = input(f"⚠️  Está seguro que desea restaurar desde {backup_file}? (s/N): ")
            if confirm.lower() != 's':
                print("❌ Restauración cancelada")
                return False
            
            # Descomprimir si es .gz
            temp_db = backup_file
            if backup_file.endswith('.gz'):
                import gzip
                temp_db = backup_file[:-3]
                with gzip.open(backup_file, 'rt') as f_in:
                    with open(temp_db, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
            
            # Backup actual antes de restaurar
            if os.path.exists(self.db_path):
                backup_before = f"{self.db_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(self.db_path, backup_before)
                print(f"📦 Backup previo guardado: {backup_before}")
            
            # Restaurar
            shutil.copy2(temp_db, self.db_path)
            
            # Limpiar archivo temporal
            if backup_file.endswith('.gz'):
                os.remove(temp_db)
            
            print("✅ Base de datos restaurada exitosamente")
            return True
                
        except Exception as e:
            print(f"❌ Error restaurando base de datos: {str(e)}")
            return False
    
    def list_backups(self) -> dict:
        """Listar todos los backups disponibles"""
        backups = {
            'diarios': [],
            'semanales': [],
            'manuales': []
        }
        
        for backup_type in backups.keys():
            type_dir = os.path.join(self.backup_dir, backup_type)
            if os.path.exists(type_dir):
                for filename in os.listdir(type_dir):
                    filepath = os.path.join(type_dir, filename)
                    if os.path.isfile(filepath):
                        stat = os.stat(filepath)
                        backups[backup_type].append({
                            'filename': filename,
                            'filepath': filepath,
                            'size': self._format_size(stat.st_size),
                            'date': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                        })
        
        # Ordenar por fecha (más reciente primero)
        for backup_type in backups:
            backups[backup_type].sort(key=lambda x: x['date'], reverse=True)
        
        return backups
    
    def clean_old_backups(self):
        """Eliminar backups antiguos según configuración"""
        cutoff_date = datetime.now() - timedelta(days=7)
        
        deleted_count = 0
        
        for backup_type in ['diarios', 'semanales', 'manuales']:
            type_dir = os.path.join(self.backup_dir, backup_type)
            if os.path.exists(type_dir):
                for filename in os.listdir(type_dir):
                    filepath = os.path.join(type_dir, filename)
                    if os.path.isfile(filepath):
                        file_date = datetime.fromtimestamp(os.path.getmtime(filepath))
                        if file_date < cutoff_date:
                            os.remove(filepath)
                            deleted_count += 1
                            print(f"🗑️  Backup antiguo eliminado: {filename}")
        
        print(f"✅ Limpieza completada. {deleted_count} backups antiguos eliminados")
        return deleted_count
    
    def backup_daily(self):
        """Backup diario automático"""
        print("📅 Iniciando backup diario programado...")
        filepath = self.create_full_backup('daily')
        if filepath:
            print(f"✅ Backup diario completado: {os.path.basename(filepath)}")
        else:
            print("❌ Error en backup diario")
    
    def backup_weekly(self):
        """Backup semanal automático"""
        print("📅 Iniciando backup semanal programado...")
        filepath = self.create_full_backup('weekly')
        if filepath:
            print(f"✅ Backup semanal completado: {os.path.basename(filepath)}")
        else:
            print("❌ Error en backup semanal")
    
    def start_scheduler(self):
        """Iniciar programador de backups automáticos"""
        print("🚀 Iniciando programador de backups automáticos...")
        
        # Schedule daily backup at 2 AM
        schedule.every().day.at("02:00").do(self.backup_daily)
        
        # Schedule weekly backup on Sunday at 3 AM
        schedule.every().sunday.at("03:00").do(self.backup_weekly)
        
        # Schedule cleanup every Monday at 4 AM
        schedule.every().monday.at("04:00").do(self.clean_old_backups)
        
        print("✅ Programador iniciado. Backups automáticos configurados:")
        print("   - Diario: 2:00 AM")
        print("   - Semanal: Domingo 3:00 AM") 
        print("   - Limpieza: Lunes 4:00 AM")
        
        # Keep the scheduler running
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def _format_size(self, size_bytes: int) -> str:
        """Formatear tamaño de archivo en formato legible"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    def verify_backup_integrity(self, backup_file: str) -> bool:
        """Verificar integridad del archivo de backup"""
        try:
            if backup_file.endswith('.gz'):
                # Verificar archivo gzip
                import gzip
                with gzip.open(backup_file, 'rb') as f:
                    f.read(1024)  # Leer primeros bytes para verificar
            else:
                # Verificar archivo de base de datos
                with open(backup_file, 'rb') as f:
                    f.read(1024)
            
            print(f"✅ Backup {os.path.basename(backup_file)} parece estar intacto")
            return True
            
        except Exception as e:
            print(f"❌ Backup {os.path.basename(backup_file)} está corrupto: {str(e)}")
            return False

# Funciones para uso desde línea de comandos
def create_manual_backup():
    """Crear backup manual desde línea de comandos"""
    backup_manager = BackupManager()
    filepath = backup_manager.create_full_backup('manual')
    if filepath:
        print(f"✅ Backup manual creado: {filepath}")
    else:
        print("❌ Error creando backup manual")

def list_all_backups():
    """Listar todos los backups"""
    backup_manager = BackupManager()
    backups = backup_manager.list_backups()
    
    print("\n📋 BACKUPS DISPONIBLES")
    print("=" * 50)
    
    for backup_type, files in backups.items():
        if files:
            print(f"\n📁 {backup_type.upper()}:")
            for file_info in files:
                print(f"  📄 {file_info['filename']}")
                print(f"     📅 {file_info['date']} | 📏 {file_info['size']}")
        else:
            print(f"\n📁 {backup_type.upper()}: (vacío)")

def start_backup_daemon():
    """Iniciar demonio de backups"""
    backup_manager = BackupManager()
    try:
        backup_manager.start_scheduler()
    except KeyboardInterrupt:
        print("\n⏹️  Programador de backups detenido")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python backup.py [create|list|start|restore <archivo>]")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == 'create':
        create_manual_backup()
    elif command == 'list':
        list_all_backups()
    elif command == 'start':
        start_backup_daemon()
    elif command == 'restore' and len(sys.argv) > 2:
        backup_manager = BackupManager()
        backup_manager.restore_backup(sys.argv[2])
    else:
        print("Comando no reconocido")
        sys.exit(1)