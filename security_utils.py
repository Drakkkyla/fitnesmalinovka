import hashlib
import base64
import os
import time

# Секретная соль для генерации ключей.
# В реальном проекте это должно быть надежно спрятано.
SECRET_SALT = b"fitness_clicker_super_secret_salt_2024"

def generate_key(days_valid=30):
    """
    Генерирует ключ, который содержит дату создания и подпись.
    Формат: timestamp_signature
    """
    timestamp = int(time.time())
    # Добавляем случайные байты для уникальности
    random_part = os.urandom(4).hex()
    
    raw_data = f"{timestamp}:{days_valid}:{random_part}"
    
    # Создаем подпись
    signature = _create_signature(raw_data)
    
    # Кодируем все в одну строку
    key_payload = f"{raw_data}|{signature}"
    key_bytes = key_payload.encode('utf-8')
    return base64.b64encode(key_bytes).decode('utf-8')

def verify_key(key_str):
    """
    Проверяет валидность ключа.
    Возвращает (True, "Message") или (False, "Error").
    """
    try:
        decoded = base64.b64decode(key_str).decode('utf-8')
        
        if "|" not in decoded:
            return False, "Неверный формат ключа"
            
        raw_data, signature = decoded.split("|")
        
        # Проверяем подпись
        expected_signature = _create_signature(raw_data)
        if signature != expected_signature:
            return False, "Недействительный ключ (подпись не совпадает)"
            
        # Проверяем срок действия
        timestamp, days_valid, _ = raw_data.split(":")
        creation_time = int(timestamp)
        days = int(days_valid)
        
        if days == 0: # 0 = вечный ключ
            return True, "Вечный ключ активирован"
            
        expiration_time = creation_time + (days * 24 * 60 * 60)
        if time.time() > expiration_time:
            return False, "Срок действия ключа истек"
            
        return True, f"Ключ активен. Осталось дней: {int((expiration_time - time.time()) / 86400)}"
        
    except Exception as e:
        return False, f"Ошибка проверки ключа: {str(e)}"

def _create_signature(data):
    """Создает HMAC-подобную подпись"""
    h = hashlib.sha256()
    h.update(data.encode('utf-8'))
    h.update(SECRET_SALT)
    return h.hexdigest()[:16] # Берем первые 16 символов хеша

