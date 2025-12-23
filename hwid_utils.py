import platform
import subprocess
import hashlib
import uuid
import sys

def get_hwid():
    """
    Получает уникальный идентификатор компьютера (HWID).
    Комбинирует несколько параметров для максимальной уникальности.
    Использует PowerShell вместо устаревшей wmic.
    """
    try:
        system = platform.system()
        
        if system == "Windows":
            # Используем PowerShell для получения информации о системе
            # PowerShell работает на всех современных версиях Windows
            
            # Serial Number материнской платы
            try:
                ps_cmd = 'powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance -ClassName Win32_BaseBoard | Select-Object -ExpandProperty SerialNumber"'
                output = subprocess.check_output(
                    ps_cmd,
                    shell=True,
                    text=True,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
                ).strip()
                mb_serial = output if output else "UNKNOWN_MB"
            except:
                mb_serial = "UNKNOWN_MB"
            
            # Processor ID
            try:
                ps_cmd = 'powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance -ClassName Win32_Processor | Select-Object -ExpandProperty ProcessorId"'
                output = subprocess.check_output(
                    ps_cmd,
                    shell=True,
                    text=True,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
                ).strip()
                cpu_id = output if output else str(uuid.getnode())
            except:
                cpu_id = str(uuid.getnode())
            
            # Disk Serial Number
            try:
                ps_cmd = 'powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance -ClassName Win32_DiskDrive | Select-Object -First 1 -ExpandProperty SerialNumber"'
                output = subprocess.check_output(
                    ps_cmd,
                    shell=True,
                    text=True,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
                ).strip()
                disk_serial = output if output else "UNKNOWN_DISK"
            except:
                disk_serial = "UNKNOWN_DISK"
            
            # Machine GUID (самый надежный идентификатор Windows)
            try:
                ps_cmd = 'powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ItemPropertyValue -Path \'HKLM:\\SOFTWARE\\Microsoft\\Cryptography\' -Name MachineGuid"'
                output = subprocess.check_output(
                    ps_cmd,
                    shell=True,
                    text=True,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
                ).strip()
                machine_guid = output if output else ""
            except:
                machine_guid = ""
        
        elif system == "Linux":
            try:
                output = subprocess.check_output(
                    "sudo dmidecode -s baseboard-serial-number", 
                    shell=True, 
                    text=True,
                    stderr=subprocess.DEVNULL
                ).strip()
                mb_serial = output
            except:
                mb_serial = "UNKNOWN_MB"
            
            cpu_id = str(uuid.getnode())
            disk_serial = "LINUX_DISK"
            machine_guid = ""
        
        else:  # macOS или другое
            mb_serial = str(uuid.getnode())
            cpu_id = platform.processor()
            disk_serial = "MAC_DISK"
            machine_guid = ""
        
        # Комбинируем все идентификаторы (добавляем MAC-адрес для надежности)
        mac_address = str(uuid.getnode())
        hostname = platform.node()
        
        combined = f"{mb_serial}:{cpu_id}:{disk_serial}:{machine_guid}:{mac_address}:{hostname}"
        
        # Хешируем для получения компактного уникального ID
        hwid_hash = hashlib.sha256(combined.encode()).hexdigest()
        
        return hwid_hash
    
    except Exception as e:
        print(f"[ERROR] Не удалось получить HWID: {e}")
        # В случае ошибки используем MAC-адрес и имя компьютера
        fallback = f"{uuid.getnode()}:{platform.node()}:{sys.platform}"
        return hashlib.sha256(fallback.encode()).hexdigest()

def get_hwid_short():
    """Возвращает короткую версию HWID (первые 16 символов)"""
    return get_hwid()[:16]

def get_computer_name():
    """Возвращает имя компьютера"""
    return platform.node()

# Для отладки
if __name__ == "__main__":
    print(f"Full HWID: {get_hwid()}")
    print(f"Short HWID: {get_hwid_short()}")
    print(f"Computer Name: {get_computer_name()}")

