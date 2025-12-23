import os
import datetime

# Используем pymysql вместо mysql.connector (лучше работает с PyInstaller, нет проблем с локализацией)
import pymysql
# Эмулируем Error из mysql.connector для совместимости
Error = pymysql.Error

# Конфигурация базы данных
DB_CONFIG = {
    'host': 's2.bisquit.host',
    'port': 3306,
    'database': 's5958_keygen',
    'user': 'u5958_1X3D4BqAl7',
    'password': 'XkIpU6.D!vCdvkRkjB1X1umo',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

def _log_error(msg):
    """Логирует ошибку в файл для отладки"""
    try:
        with open("db_debug.log", "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now()}] {msg}\n")
    except:
        pass

def get_connection():
    """Устанавливает подключение к БД"""
    _log_error("Начало попытки подключения...")
    
    for attempt in range(3):
        try:
            _log_error(f"Попытка {attempt + 1}/3: Подключение к {DB_CONFIG['host']}:{DB_CONFIG['port']}")
            
            connection = pymysql.connect(**DB_CONFIG)
            
            if connection:
                _log_error("Подключение успешно установлено!")
                return connection
            else:
                _log_error("Соединение создано, но не подключено")
                
        except Error as e:
            error_str = str(e).lower()
            _log_error(f"MySQL Error: {e}")
            if attempt == 2:
                raise
        except Exception as e:
            _log_error(f"Exception: {type(e).__name__}: {e}")
            if attempt == 2:
                raise
    
    _log_error("Не удалось установить подключение после всех попыток")
    return None

def init_db():
    """Создает таблицу ключей, если её нет"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS access_keys (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    key_value VARCHAR(255) NOT NULL UNIQUE,
                    days INT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    hwid VARCHAR(255) DEFAULT NULL,
                    is_active TINYINT(1) DEFAULT 1
                )
            """)
            conn.commit()
            print("Database initialized.")
        except Error as e:
            print(f"Error init DB: {e}")
        finally:
            cursor.close()
            conn.close()

def add_key_to_db(key, days):
    """Добавляет сгенерированный ключ в базу"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            query = "INSERT INTO access_keys (key_value, days) VALUES (%s, %s)"
            cursor.execute(query, (key, days))
            conn.commit()
            return True
        except Error as e:
            print(f"Error adding key: {e}")
            return False
        finally:
            cursor.close()
            conn.close()
    return False

def check_key_in_db(key, hwid=None):
    """
    Проверяет ключ с привязкой к HWID.
    Возвращает (valid: bool, msg: str)
    """
    _log_error(f"Проверка ключа: {key[:10]}... HWID: {hwid[:16] if hwid else 'None'}")
    conn = None
    try:
        conn = get_connection()
        if not conn:
            _log_error("get_connection() вернул None")
            return False, "Ошибка подключения к серверу авторизации!"
    except Error as e:
        error_msg = str(e)
        error_lower = error_msg.lower()
        _log_error(f"MySQL Error при проверке ключа: {error_msg}")
        if "Access denied" in error_msg:
            return False, "Ошибка авторизации на сервере!"
        elif "Can't connect" in error_msg or "timed out" in error_lower:
            return False, "Не удалось подключиться к серверу авторизации. Проверьте интернет-соединение!"
        else:
            return False, f"Ошибка подключения к серверу авторизации: {error_msg}"
    except Exception as e:
        error_str = str(e).lower()
        _log_error(f"Exception при проверке ключа: {type(e).__name__}: {e}")
        return False, f"Ошибка подключения: {str(e)}"
    
    if not conn:
        _log_error("conn все еще None после всех попыток")
        return False, "Ошибка подключения к серверу авторизации!"
        
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM access_keys WHERE key_value = %s"
        cursor.execute(query, (key,))
        result = cursor.fetchone()
        
        if not result:
            return False, "Ключ не найден в базе данных!"
            
        if result['is_active'] == 0:
            return False, "Ключ заблокирован администратором!"
        
        # Проверка HWID
        db_hwid = result.get('hwid')
        
        # Если HWID не установлен в БД (первая активация)
        if not db_hwid or db_hwid == "" or db_hwid is None:
            if hwid:
                # Привязываем ключ к текущему компьютеру
                _log_error(f"Первая активация ключа. Привязка к HWID: {hwid[:16]}")
                update_query = "UPDATE access_keys SET hwid = %s WHERE key_value = %s"
                cursor.execute(update_query, (hwid, key))
                conn.commit()
                return True, f"Доступ разрешен. Тариф: {result['days']} дней."
            else:
                # HWID не передан (старая версия клиента?)
                return True, f"Доступ разрешен. Тариф: {result['days']} дней."
        
        # HWID уже установлен - проверяем совпадение
        if hwid and db_hwid != hwid:
            _log_error(f"HWID не совпадает! БД: {db_hwid[:16]}, Текущий: {hwid[:16]}")
            return False, "Ключ привязан к другому компьютеру! Обратитесь к администратору для сброса."
        
        return True, f"Доступ разрешен. Тариф: {result['days']} дней."
        
    except Error as e:
        return False, f"Ошибка базы данных: {e}"
    finally:
        if conn:
            cursor.close()
            conn.close()

def reset_hwid(key):
    """
    Сбрасывает HWID для ключа (позволяет использовать на другом компьютере).
    Возвращает (success: bool, msg: str)
    """
    conn = get_connection()
    if not conn:
        return False, "Ошибка подключения к серверу!"
    
    try:
        cursor = conn.cursor()
        
        # Проверяем существование ключа
        query = "SELECT * FROM access_keys WHERE key_value = %s"
        cursor.execute(query, (key,))
        result = cursor.fetchone()
        
        if not result:
            return False, "Ключ не найден!"
        
        if result['is_active'] == 0:
            return False, "Ключ заблокирован! Сброс невозможен."
        
        # Сбрасываем HWID
        update_query = "UPDATE access_keys SET hwid = NULL WHERE key_value = %s"
        cursor.execute(update_query, (key,))
        conn.commit()
        
        _log_error(f"HWID сброшен для ключа: {key[:10]}...")
        return True, "HWID успешно сброшен! Ключ можно активировать на другом компьютере."
        
    except Error as e:
        return False, f"Ошибка базы данных: {e}"
    finally:
        cursor.close()
        conn.close()

def get_all_keys():
    """
    Получает список всех ключей из базы данных.
    Возвращает список словарей с информацией о ключах.
    """
    conn = get_connection()
    if not conn:
        return []
    
    try:
        cursor = conn.cursor()
        query = "SELECT id, key_value, days, created_at, hwid, is_active FROM access_keys ORDER BY created_at DESC"
        cursor.execute(query)
        results = cursor.fetchall()
        return results
    except Error as e:
        print(f"Ошибка получения ключей: {e}")
        return []
    finally:
        cursor.close()
        conn.close()

def toggle_key_status(key):
    """
    Переключает статус активности ключа (блокировка/разблокировка).
    Возвращает (success: bool, new_status: int, msg: str)
    """
    conn = get_connection()
    if not conn:
        return False, 0, "Ошибка подключения!"
    
    try:
        cursor = conn.cursor()
        
        # Получаем текущий статус
        query = "SELECT is_active FROM access_keys WHERE key_value = %s"
        cursor.execute(query, (key,))
        result = cursor.fetchone()
        
        if not result:
            return False, 0, "Ключ не найден!"
        
        new_status = 0 if result['is_active'] == 1 else 1
        
        # Обновляем статус
        update_query = "UPDATE access_keys SET is_active = %s WHERE key_value = %s"
        cursor.execute(update_query, (new_status, key))
        conn.commit()
        
        status_text = "активирован" if new_status == 1 else "заблокирован"
        return True, new_status, f"Ключ {status_text}!"
        
    except Error as e:
        return False, 0, f"Ошибка: {e}"
    finally:
        cursor.close()
        conn.close()

def check_app_version(current_version):
    """
    Проверяет наличие обновлений для приложения.
    Возвращает (has_update: bool, update_info: dict)
    """
    conn = get_connection()
    if not conn:
        return False, None
    
    try:
        cursor = conn.cursor()
        
        # Получаем информацию о последней версии из таблицы app_versions
        query = """
            SELECT version, download_url, changelog, size_mb, required 
            FROM app_versions 
            WHERE is_active = 1 
            ORDER BY id DESC 
            LIMIT 1
        """
        cursor.execute(query)
        result = cursor.fetchone()
        
        if not result:
            return False, None
        
        latest_version = result['version']
        
        # Сравниваем версии (простое строковое сравнение)
        if latest_version != current_version:
            return True, {
                'version': latest_version,
                'download_url': result.get('download_url', ''),
                'changelog': result.get('changelog', 'Новая версия доступна'),
                'size_mb': float(result.get('size_mb', 0)),
                'required': bool(result.get('required', False))
            }
        
        return False, None
        
    except Error as e:
        _log_error(f"Ошибка проверки версии: {e}")
        return False, None
    finally:
        cursor.close()
        conn.close()

def init_version_table():
    """Создает таблицу версий приложения, если её нет"""
    conn = get_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_versions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    version VARCHAR(50) NOT NULL,
                    download_url TEXT NOT NULL,
                    changelog TEXT,
                    size_mb DECIMAL(10,2) DEFAULT 0,
                    required TINYINT(1) DEFAULT 0,
                    is_active TINYINT(1) DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
            print("Version table initialized.")
        except Error as e:
            print(f"Error init version table: {e}")
        finally:
            cursor.close()
            conn.close()
