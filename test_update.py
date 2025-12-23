"""
Скрипт для тестирования системы автообновления
Запустите для проверки работоспособности без запуска основного приложения
"""

import sys
import time
from update_manager import UpdateManager
import db_utils

def test_db_connection():
    """Проверка подключения к БД"""
    print("=" * 60)
    print("ТЕСТ 1: Проверка подключения к базе данных")
    print("=" * 60)
    try:
        conn = db_utils.get_connection()
        if conn:
            print("✓ Подключение к БД успешно!")
            conn.close()
            return True
        else:
            print("✗ Не удалось подключиться к БД")
            return False
    except Exception as e:
        print(f"✗ Ошибка подключения: {e}")
        return False

def test_version_table():
    """Проверка существования таблицы версий"""
    print("\n" + "=" * 60)
    print("ТЕСТ 2: Проверка таблицы app_versions")
    print("=" * 60)
    try:
        # Пытаемся создать таблицу (безопасная операция с IF NOT EXISTS)
        db_utils.init_version_table()
        print("✓ Таблица app_versions существует")
        
        # Проверяем наличие записей
        conn = db_utils.get_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as cnt FROM app_versions WHERE is_active = 1")
            result = cursor.fetchone()
            count = result['cnt']
            
            if count > 0:
                print(f"✓ Найдено активных версий: {count}")
                
                # Показываем последнюю версию
                cursor.execute("""
                    SELECT version, size_mb, created_at 
                    FROM app_versions 
                    WHERE is_active = 1 
                    ORDER BY id DESC 
                    LIMIT 1
                """)
                latest = cursor.fetchone()
                print(f"  Последняя версия: {latest['version']}")
                print(f"  Размер: {latest['size_mb']} MB")
                print(f"  Дата: {latest['created_at']}")
            else:
                print("⚠ Активных версий не найдено!")
                print("  Запустите SQL_SETUP.sql для добавления версий")
                return False
            
            cursor.close()
            conn.close()
            return True
    except Exception as e:
        print(f"✗ Ошибка: {e}")
        return False

def test_update_check():
    """Проверка поиска обновлений"""
    print("\n" + "=" * 60)
    print("ТЕСТ 3: Проверка наличия обновлений")
    print("=" * 60)
    try:
        manager = UpdateManager()
        print(f"Текущая версия приложения: {manager.current_version}")
        print("Проверка обновлений...")
        
        has_update, info = manager.check_for_updates()
        
        if has_update:
            print("\n✓ Доступно обновление!")
            print(f"  Новая версия: {info['version']}")
            print(f"  Размер: {info['size_mb']} MB")
            print(f"  Обязательное: {'Да' if info['required'] else 'Нет'}")
            print(f"  URL: {info['download_url']}")
            print(f"\n  Changelog:")
            for line in info['changelog'].split('\n'):
                print(f"    {line}")
            return True
        else:
            print("✓ У вас последняя версия")
            return True
            
    except Exception as e:
        print(f"✗ Ошибка проверки обновлений: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_download_simulation():
    """Симуляция загрузки (без реального скачивания)"""
    print("\n" + "=" * 60)
    print("ТЕСТ 4: Проверка URL доступности")
    print("=" * 60)
    try:
        manager = UpdateManager()
        has_update, info = manager.check_for_updates()
        
        if not has_update:
            print("⚠ Обновлений нет, пропускаем тест")
            return True
        
        url = info['download_url']
        print(f"Проверка URL: {url}")
        
        import requests
        response = requests.head(url, timeout=10, allow_redirects=True)
        
        if response.status_code == 200:
            size = int(response.headers.get('content-length', 0))
            size_mb = size / (1024 * 1024)
            print(f"✓ URL доступен")
            print(f"  Размер файла: {size_mb:.2f} MB")
            return True
        else:
            print(f"⚠ URL вернул код: {response.status_code}")
            print("  Файл может быть недоступен")
            return False
            
    except requests.exceptions.Timeout:
        print("✗ Timeout при проверке URL")
        return False
    except requests.exceptions.ConnectionError:
        print("✗ Ошибка подключения к серверу файлов")
        return False
    except Exception as e:
        print(f"⚠ Не удалось проверить URL: {e}")
        return True  # Не критично

def main():
    """Главная функция тестирования"""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 10 + "ТЕСТИРОВАНИЕ СИСТЕМЫ АВТООБНОВЛЕНИЯ" + " " * 12 + "║")
    print("║" + " " * 20 + "Cassius Fitness v2.6" + " " * 18 + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    
    results = []
    
    # Запускаем тесты
    results.append(("Подключение к БД", test_db_connection()))
    
    if results[-1][1]:  # Если БД доступна
        results.append(("Таблица версий", test_version_table()))
        results.append(("Проверка обновлений", test_update_check()))
        results.append(("Доступность файлов", test_download_simulation()))
    
    # Итоги
    print("\n" + "=" * 60)
    print("ИТОГИ ТЕСТИРОВАНИЯ")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status:8} | {name}")
    
    print("=" * 60)
    print(f"Результат: {passed}/{total} тестов пройдено")
    
    if passed == total:
        print("\n🎉 Все тесты пройдены успешно!")
        print("   Система автообновления готова к работе.")
    else:
        print("\n⚠ Некоторые тесты не пройдены!")
        print("   Проверьте конфигурацию и доступность сервисов.")
    
    print("\n" + "=" * 60)
    
    return passed == total

if __name__ == "__main__":
    success = main()
    
    print("\nНажмите Enter для выхода...")
    input()
    
    sys.exit(0 if success else 1)

