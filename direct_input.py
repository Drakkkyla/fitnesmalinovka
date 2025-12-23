"""
Профессиональный модуль для отправки клавиш через Interception Driver
Оптимизирован для надежной работы без ошибок
"""
import ctypes
import os
import time

# Путь к DLL
DLL_PATH = os.path.abspath(r"Interception\Interception\library\x64\interception.dll")
if not os.path.exists(DLL_PATH):
    DLL_PATH = os.path.abspath(r"Interception\library\x64\interception.dll")

# Загрузка библиотеки
try:
    _interception = ctypes.cdll.LoadLibrary(DLL_PATH)
    print(f"[INTERCEPTION] Драйвер загружен из {DLL_PATH}")
except Exception as e:
    print(f"[INTERCEPTION] CRITICAL: Could not load interception.dll from {DLL_PATH}: {e}")
    _interception = None

# Типы данных C
INTERCEPTION_KEYBOARD = 1
INTERCEPTION_KEY_DOWN = 0x00
INTERCEPTION_KEY_UP = 0x01

class InterceptionKeyStroke(ctypes.Structure):
    _fields_ = [
        ("code", ctypes.c_ushort),
        ("state", ctypes.c_ushort),
        ("information", ctypes.c_uint),
        ("rolling", ctypes.c_short),
        ("x", ctypes.c_int),
        ("y", ctypes.c_int)
    ]

# Настраиваем сигнатуры функций (ОЧЕНЬ ВАЖНО для x64)
if _interception:
    # interception_create_context returns void* (c_void_p)
    _interception.interception_create_context.restype = ctypes.c_void_p
    _interception.interception_create_context.argtypes = []
    
    # interception_destroy_context(void* context)
    _interception.interception_destroy_context.restype = None
    _interception.interception_destroy_context.argtypes = [ctypes.c_void_p]
    
    # interception_is_keyboard(int device)
    _interception.interception_is_keyboard.restype = ctypes.c_int
    _interception.interception_is_keyboard.argtypes = [ctypes.c_int]
    
    # interception_send(void* context, int device, void* stroke, uint nstroke)
    _interception.interception_send.restype = ctypes.c_int
    _interception.interception_send.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(InterceptionKeyStroke), ctypes.c_uint]

# Скан-коды клавиш
SCANS = {
    'q': 0x10, 'w': 0x11, 'e': 0x12,
    'a': 0x1E, 's': 0x1F, 'd': 0x20,
    'space': 0x39, ' ': 0x39  # Пробел
}

# Глобальный контекст
context = None

def init():
    """Инициализирует контекст Interception"""
    global context
    if not _interception:
        print("[INTERCEPTION] Драйвер не загружен (_interception = None)")
        return False
        
    if context is None:
        try:
            context = _interception.interception_create_context()
            if context:
                print(f"[INTERCEPTION] Контекст инициализирован: {hex(context)}")
                return True
            else:
                print("[INTERCEPTION] CRITICAL: Не удалось создать контекст (context = None)")
                print("[INTERCEPTION] Возможно драйвер не установлен. Запустите install_driver.bat от имени администратора")
                return False
        except Exception as e:
            print(f"[INTERCEPTION] CRITICAL: Ошибка создания контекста: {e}")
            return False
    return True

def cleanup():
    """Очищает контекст Interception"""
    global context
    if _interception and context:
        try:
            _interception.interception_destroy_context(context)
            context = None
            print("[INTERCEPTION] Контекст очищен")
        except Exception as e:
            print(f"[INTERCEPTION] Ошибка при очистке контекста: {e}")

def press(key_char):
    """
    Нажимает клавишу через Interception Driver
    Возвращает True при успехе, False при ошибке
    """
    if not _interception:
        print("[INTERCEPTION] ERROR: Драйвер не загружен")
        return False
    
    if not init():
        print("[INTERCEPTION] ERROR: Контекст не инициализирован")
        return False
    
    if not context:
        print("[INTERCEPTION] ERROR: context = None")
        return False
    
    # Нормализация ключа (не используем strip() для пробела)
    key = key_char.lower()
    # Обработка пробела: ' ' -> 'space'
    if key == ' ':
        key = 'space'
    else:
        key = key.strip()
    
    if not key or key not in SCANS:
        print(f"[INTERCEPTION] ERROR: Клавиша '{key_char}' не найдена в SCANS")
        return False
    
    code = SCANS[key]
    
    # Создаем структуру для нажатия
    stroke = InterceptionKeyStroke()
    stroke.code = code
    stroke.information = 0
    stroke.rolling = 0
    stroke.x = 0
    stroke.y = 0
    
    # Оптимизированные тайминги для надежности
    KEY_DOWN_DURATION = 0.08
    KEY_UP_DELAY = 0.02
    
    # Ищем клавиатуру и отправляем нажатие
    for dev in range(1, 11):
        try:
            if _interception.interception_is_keyboard(dev):
                # KeyDown
                stroke.state = INTERCEPTION_KEY_DOWN
                result_down = _interception.interception_send(
                    context, dev, ctypes.byref(stroke), 1
                )
                
                if result_down == 0:
                    print(f"[INTERCEPTION] Устройство {dev}: KeyDown не отправлен (result=0)")
                    continue
                
                time.sleep(KEY_DOWN_DURATION)
                
                # KeyUp
                stroke.state = INTERCEPTION_KEY_UP
                result_up = _interception.interception_send(
                    context, dev, ctypes.byref(stroke), 1
                )
                
                if result_up == 0:
                    print(f"[INTERCEPTION] Устройство {dev}: KeyUp не отправлен (result=0)")
                    continue
                
                time.sleep(KEY_UP_DELAY)
                print(f"[INTERCEPTION] OK: Клавиша '{key_char}' нажата через устройство {dev}")
                return True
        except Exception as e:
            print(f"[INTERCEPTION] ERROR на устройстве {dev}: {e}")
            continue
    
    print(f"[INTERCEPTION] FAIL: Не найдено подходящее клавиатурное устройство для '{key_char}'")
    return False
