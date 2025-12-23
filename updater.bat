@echo off
chcp 65001 >nul
title Cassius Fitness - Установка обновления

color 0A
echo.
echo ════════════════════════════════════════════════════
echo          Cassius Fitness Auto-Updater v1.0
echo ════════════════════════════════════════════════════
echo.

REM Параметры (будут переданы из Python)
set "UPDATE_FILE=%~1"
set "CURRENT_EXE=%~2"
set "BACKUP_EXE=%~3"

if "%UPDATE_FILE%"=="" (
    echo [ОШИБКА] Не указан файл обновления!
    pause
    exit /b 1
)

if not exist "%UPDATE_FILE%" (
    echo [ОШИБКА] Файл обновления не найден: %UPDATE_FILE%
    pause
    exit /b 1
)

echo [Шаг 1/5] Ожидание закрытия приложения...
timeout /t 3 /nobreak >nul

REM Принудительно закрываем процесс (если завис)
taskkill /F /IM "FitnessBot.exe" >nul 2>&1
timeout /t 1 /nobreak >nul

echo [Шаг 2/5] Создание резервной копии...
if exist "%CURRENT_EXE%" (
    copy /Y "%CURRENT_EXE%" "%BACKUP_EXE%" >nul
    if errorlevel 1 (
        color 0C
        echo [ОШИБКА] Не удалось создать резервную копию!
        echo Возможно, файл используется другим процессом.
        pause
        exit /b 1
    )
    echo    ✓ Резервная копия создана
) else (
    echo    ! Текущий файл не найден, продолжаем...
)

echo [Шаг 3/5] Установка обновления...
timeout /t 1 /nobreak >nul

copy /Y "%UPDATE_FILE%" "%CURRENT_EXE%" >nul
if errorlevel 1 (
    color 0C
    echo [ОШИБКА] Не удалось установить обновление!
    echo.
    echo [Восстановление] Откат к предыдущей версии...
    if exist "%BACKUP_EXE%" (
        copy /Y "%BACKUP_EXE%" "%CURRENT_EXE%" >nul
        echo    ✓ Восстановление успешно
    )
    pause
    exit /b 1
)
echo    ✓ Обновление установлено

echo [Шаг 4/5] Очистка временных файлов...
if exist "%UPDATE_FILE%" del /F /Q "%UPDATE_FILE%" >nul 2>&1
if exist "%BACKUP_EXE%" del /F /Q "%BACKUP_EXE%" >nul 2>&1
echo    ✓ Очистка выполнена

echo [Шаг 5/5] Запуск приложения...
timeout /t 2 /nobreak >nul

if exist "%CURRENT_EXE%" (
    start "" "%CURRENT_EXE%"
    echo    ✓ Приложение запущено
) else (
    color 0C
    echo [ОШИБКА] Не удалось найти исполняемый файл!
    pause
    exit /b 1
)

echo.
color 0A
echo ════════════════════════════════════════════════════
echo    ✓ Обновление успешно установлено!
echo ════════════════════════════════════════════════════
timeout /t 3 /nobreak >nul
exit

