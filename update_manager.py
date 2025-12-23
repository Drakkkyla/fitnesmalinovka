"""
Модуль автообновления для Cassius Fitness
Проверяет наличие новых версий, скачивает и устанавливает обновления
"""

import os
import json
import time
import requests
import subprocess
import tempfile
import shutil
from typing import Tuple, Optional, Dict
from pathlib import Path
import db_utils

CURRENT_VERSION = "2.6"
UPDATE_CHECK_TIMEOUT = 10  # секунд
DOWNLOAD_TIMEOUT = 300  # секунд


class UpdateManager:
    def __init__(self):
        self.current_version = CURRENT_VERSION
        self.temp_dir = tempfile.gettempdir()
        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        
    def check_for_updates(self) -> Tuple[bool, Optional[Dict]]:
        """
        Проверяет наличие обновлений через БД
        Returns: (has_update, update_info)
        update_info = {
            'version': '2.7',
            'download_url': 'http://...',
            'changelog': 'Список изменений',
            'size_mb': 5.2,
            'required': False  # Обязательное ли обновление
        }
        """
        try:
            has_update, info = db_utils.check_app_version(self.current_version)
            return has_update, info
                
        except Exception as e:
            print(f"[UPDATE] Ошибка проверки обновлений: {e}")
            return False, None
    
    def download_update(self, download_url: str, progress_callback=None) -> Tuple[bool, Optional[str]]:
        """
        Скачивает файл обновления
        Returns: (success, file_path)
        """
        try:
            temp_file = os.path.join(self.temp_dir, "FitnessBot_Update.exe")
            
            print(f"[UPDATE] Начало загрузки с {download_url}")
            
            response = requests.get(download_url, stream=True, timeout=DOWNLOAD_TIMEOUT)
            total_size = int(response.headers.get('content-length', 0))
            
            if response.status_code != 200:
                return False, None
            
            downloaded = 0
            with open(temp_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        if progress_callback and total_size > 0:
                            progress = (downloaded / total_size) * 100
                            progress_callback(progress)
            
            print(f"[UPDATE] Загрузка завершена: {temp_file}")
            return True, temp_file
            
        except Exception as e:
            print(f"[UPDATE] Ошибка загрузки: {e}")
            return False, None
    
    def prepare_updater_script(self, update_file: str) -> str:
        """
        Создает временный BAT-скрипт для обновления
        """
        current_exe = os.path.join(self.app_dir, "FitnessBot.exe")
        backup_exe = os.path.join(self.app_dir, "FitnessBot.exe.backup")
        
        # Скрипт обновления
        script_content = f"""@echo off
chcp 65001 >nul
echo ====================================
echo   Cassius Fitness - Обновление
echo ====================================
echo.

echo [1/4] Ожидание закрытия приложения...
timeout /t 2 /nobreak >nul

echo [2/4] Создание резервной копии...
if exist "{current_exe}" (
    copy /Y "{current_exe}" "{backup_exe}" >nul
    if errorlevel 1 (
        echo ОШИБКА: Не удалось создать резервную копию!
        pause
        exit /b 1
    )
)

echo [3/4] Установка обновления...
copy /Y "{update_file}" "{current_exe}" >nul
if errorlevel 1 (
    echo ОШИБКА: Не удалось установить обновление!
    echo Восстановление из резервной копии...
    copy /Y "{backup_exe}" "{current_exe}" >nul
    pause
    exit /b 1
)

echo [4/4] Удаление временных файлов...
del /F /Q "{update_file}" >nul 2>&1
del /F /Q "{backup_exe}" >nul 2>&1

echo.
echo ✓ Обновление успешно установлено!
echo Запуск приложения...
timeout /t 2 /nobreak >nul

start "" "{current_exe}"
exit
"""
        
        updater_path = os.path.join(self.temp_dir, "update_installer.bat")
        with open(updater_path, 'w', encoding='utf-8') as f:
            f.write(script_content)
        
        return updater_path
    
    def install_update(self, update_file: str) -> bool:
        """
        Запускает процесс установки обновления
        Приложение будет закрыто, обновлено и перезапущено
        """
        try:
            updater_script = self.prepare_updater_script(update_file)
            
            # Запускаем скрипт обновления в отдельном процессе
            subprocess.Popen(
                ['cmd.exe', '/c', updater_script],
                creationflags=subprocess.CREATE_NEW_CONSOLE | subprocess.DETACHED_PROCESS
            )
            
            print("[UPDATE] Updater запущен, закрытие приложения...")
            return True
            
        except Exception as e:
            print(f"[UPDATE] Ошибка установки обновления: {e}")
            return False
    
    def get_changelog_text(self, changelog: str) -> str:
        """
        Форматирует changelog для отображения
        """
        if not changelog:
            return "Новая версия содержит улучшения и исправления"
        
        # Если changelog в JSON формате
        try:
            changes = json.loads(changelog)
            if isinstance(changes, list):
                return "\n".join(f"• {item}" for item in changes)
            return str(changes)
        except:
            return changelog


def check_update_silent() -> Optional[Dict]:
    """
    Тихая проверка обновлений (без UI)
    Используется при старте приложения
    """
    manager = UpdateManager()
    has_update, info = manager.check_for_updates()
    return info if has_update else None


def download_and_install(download_url: str, progress_callback=None) -> bool:
    """
    Полный цикл: скачивание + установка
    Returns: True если успешно запущена установка
    """
    manager = UpdateManager()
    
    # Скачивание
    success, update_file = manager.download_update(download_url, progress_callback)
    if not success or not update_file:
        return False
    
    # Установка
    return manager.install_update(update_file)


if __name__ == "__main__":
    # Тестирование
    print("Проверка обновлений...")
    manager = UpdateManager()
    has_update, info = manager.check_for_updates()
    
    if has_update:
        print(f"✓ Доступна новая версия: {info['version']}")
        print(f"  Размер: {info['size_mb']} MB")
        print(f"  Changelog: {info['changelog']}")
    else:
        print("✓ У вас последняя версия")

