@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

:: ========================================================
:: CASSIUS FITNESS - RELEASE BUILD SCRIPT
:: ========================================================

color 0A
title Cassius Fitness - Release Builder

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║       CASSIUS FITNESS - RELEASE BUILD SCRIPT          ║
echo ╚════════════════════════════════════════════════════════╝
echo.

set "ERROR_COUNT=0"

:: ========================================================
:: 1. Установка PyInstaller
:: ========================================================
echo [1/5] Установка PyInstaller...
pip install pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Не удалось установить PyInstaller
    set /a ERROR_COUNT+=1
    goto :error_exit
) else (
    echo [OK] PyInstaller установлен
)
echo.

:: ========================================================
:: 2. Проверка файлов
:: ========================================================
echo [2/5] Проверка необходимых файлов...

if not exist "app_flet.py" (
    echo [ERROR] app_flet.py не найден!
    set /a ERROR_COUNT+=1
    goto :error_exit
)
if not exist "keygen_flet.py" (
    echo [ERROR] keygen_flet.py не найден!
    set /a ERROR_COUNT+=1
    goto :error_exit
)
if not exist "Frame-14.ico" (
    echo [WARNING] Frame-14.ico не найден! Иконка не будет применена.
)

echo [OK] Все необходимые файлы найдены
echo.

:: ========================================================
:: 3. Сборка FitnessBot.exe
:: ========================================================
echo [3/5] Сборка FitnessBot.exe...
echo   Это может занять несколько минут...

if exist "FitnessBot.spec" (
    pyinstaller --noconfirm --clean FitnessBot.spec
) else (
    echo [INFO] FitnessBot.spec не найден, создаю автоматически...
    pyinstaller --noconfirm --onefile --windowed ^
        --icon=Frame-14.ico ^
        --name=FitnessBot ^
        app_flet.py
)

if errorlevel 1 (
    echo [ERROR] Не удалось собрать FitnessBot.exe
    set /a ERROR_COUNT+=1
    goto :error_exit
) else (
    echo [OK] FitnessBot.exe собран успешно
)
echo.

:: ========================================================
:: 4. Сборка KeyGen.exe
:: ========================================================
echo [4/5] Сборка KeyGen.exe...

if exist "KeyGen.spec" (
    pyinstaller --noconfirm --clean KeyGen.spec
) else (
    echo [INFO] KeyGen.spec не найден, создаю автоматически...
    pyinstaller --noconfirm --onefile --windowed ^
        --icon=Frame-14.ico ^
        --name=KeyGen ^
        keygen_flet.py
)

if errorlevel 1 (
    echo [ERROR] Не удалось собрать KeyGen.exe
    set /a ERROR_COUNT+=1
    goto :error_exit
) else (
    echo [OK] KeyGen.exe собран успешно
)
echo.

:: ========================================================
:: 5. Создание RELEASE папки
:: ========================================================
echo [5/5] Создание RELEASE папки...

if exist "RELEASE" (
    echo   Удаление старой RELEASE папки...
    rmdir /s /q "RELEASE" 2>nul
)

mkdir "RELEASE" 2>nul
if errorlevel 1 (
    echo [ERROR] Не удалось создать RELEASE папку
    set /a ERROR_COUNT+=1
    goto :error_exit
)

:: Копирование файлов
echo   Копирование файлов...
copy "dist\FitnessBot.exe" "RELEASE\" >nul 2>&1
copy "dist\KeyGen.exe" "RELEASE\" >nul 2>&1
copy "Frame-14.ico" "RELEASE\" >nul 2>&1
copy "install_driver.bat" "RELEASE\" >nul 2>&1

:: Копирование Interception драйвера
if exist "Interception" (
    echo   Копирование драйвера Interception...
    xcopy /E /I /Y "Interception" "RELEASE\Interception" >nul 2>&1
    echo [OK] Драйвер Interception скопирован
)

:: Создание README
(
    echo ════════════════════════════════════════════════════════
    echo          CASSIUS FITNESS - УСТАНОВКА
    echo ════════════════════════════════════════════════════════
    echo.
    echo 📦 УСТАНОВКА:
    echo.
    echo 1. Правой кнопкой на "install_driver.bat" ^> Запустить от имени администратора
    echo    ⚠️ ОБЯЗАТЕЛЬНА ПЕРЕЗАГРУЗКА после установки драйвера!
    echo.
    echo 2. Запустите "FitnessBot.exe" для начала работы
    echo.
    echo 3. Введите лицензионный ключ при первом запуске
    echo.
    echo ════════════════════════════════════════════════════════
    echo.
    echo 🔑 ДЛЯ АДМИНИСТРАТОРОВ:
    echo.
    echo Запустите "KeyGen.exe" для генерации лицензионных ключей
    echo.
    echo ════════════════════════════════════════════════════════
    echo        © 2024 Cassius Fitness. Все права защищены.
    echo ════════════════════════════════════════════════════════
) > "RELEASE\READ_ME.txt"

echo [OK] RELEASE папка создана
echo.

:: Получаем размер файла
for %%F in ("RELEASE\FitnessBot.exe") do set FILE_SIZE=%%~zF
set /a SIZE_MB=!FILE_SIZE! / 1048576
set /a SIZE_KB=(!FILE_SIZE! - !SIZE_MB! * 1048576) / 1024

:: ========================================================
:: Успешное завершение
:: ========================================================
echo ════════════════════════════════════════════════════════
echo          ✅ СБОРКА ЗАВЕРШЕНА УСПЕШНО!
echo ════════════════════════════════════════════════════════
echo.
echo 📦 Информация о релизе:
echo   Размер:        !SIZE_MB!.!SIZE_KB! MB
echo   Папка:         RELEASE\
echo.
echo 📂 Файлы в RELEASE:
echo   - FitnessBot.exe
echo   - KeyGen.exe
echo   - install_driver.bat
echo   - Frame-14.ico
echo   - READ_ME.txt
echo   - Interception\
echo.
echo ════════════════════════════════════════════════════════
echo.

goto :end

:error_exit
echo.
echo ════════════════════════════════════════════════════════
echo          ❌ СБОРКА ЗАВЕРШИЛАСЬ С ОШИБКАМИ!
echo ════════════════════════════════════════════════════════
echo.
echo Количество ошибок: %ERROR_COUNT%
echo Проверьте сообщения выше для деталей.
echo.
goto :end

:end
echo Нажмите любую клавишу для выхода...
pause >nul
endlocal
