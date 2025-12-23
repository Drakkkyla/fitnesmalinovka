@echo off
setlocal enabledelayedexpansion

:: ========================================================
:: PREPARING RELEASE BUILD
:: ========================================================
echo.
echo ========================================================
echo          PREPARING RELEASE BUILD
echo ========================================================
echo.

set "ERROR_COUNT=0"

:: ========================================================
:: 1. Установка PyInstaller
:: ========================================================
echo [1/6] Installing PyInstaller...
pip install pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Failed to install PyInstaller
    set /a ERROR_COUNT+=1
    goto :error_exit
) else (
    echo [OK] PyInstaller installed successfully
)
echo.

:: ========================================================
:: 2. Проверка наличия необходимых файлов
:: ========================================================
echo [2/6] Checking required files...
if not exist "FitnessBot.spec" (
    echo [ERROR] FitnessBot.spec not found!
    set /a ERROR_COUNT+=1
    goto :error_exit
)
if not exist "KeyGen.spec" (
    echo [ERROR] KeyGen.spec not found!
    set /a ERROR_COUNT+=1
    goto :error_exit
)
if not exist "Frame-14.ico" (
    echo [WARNING] Frame-14.ico not found! Icons will not be applied to executables.
) else (
    echo [OK] Icon file found
)
echo [OK] All .spec files found
echo.

:: ========================================================
:: 3. Сборка FitnessBot.exe
:: ========================================================
echo [3/6] Building FitnessBot...
pyinstaller --noconfirm --clean FitnessBot.spec
if errorlevel 1 (
    echo [ERROR] Failed to build FitnessBot.exe
    set /a ERROR_COUNT+=1
    goto :error_exit
) else (
    echo [OK] FitnessBot.exe built successfully
)
echo.

:: ========================================================
:: 4. Сборка KeyGen.exe
:: ========================================================
echo [4/6] Building KeyGen...
pyinstaller --noconfirm --clean KeyGen.spec
if errorlevel 1 (
    echo [ERROR] Failed to build KeyGen.exe
    set /a ERROR_COUNT+=1
    goto :error_exit
) else (
    echo [OK] KeyGen.exe built successfully
)
echo.

:: ========================================================
:: 5. Проверка собранных файлов
:: ========================================================
if not exist "dist\FitnessBot.exe" (
    echo [ERROR] FitnessBot.exe not found in dist folder!
    set /a ERROR_COUNT+=1
    goto :error_exit
)
if not exist "dist\KeyGen.exe" (
    echo [ERROR] KeyGen.exe not found in dist folder!
    set /a ERROR_COUNT+=1
    goto :error_exit
)
echo [OK] All executables built successfully
echo.

:: ========================================================
:: 6. Создание папки релиза
:: ========================================================
echo [5/6] Creating RELEASE folder...
if exist "RELEASE" (
    echo Removing old RELEASE folder...
    rmdir /s /q "RELEASE"
    if errorlevel 1 (
        echo [ERROR] Failed to remove old RELEASE folder
        set /a ERROR_COUNT+=1
        goto :error_exit
    )
)
mkdir "RELEASE"
if errorlevel 1 (
    echo [ERROR] Failed to create RELEASE folder
    set /a ERROR_COUNT+=1
    goto :error_exit
)
echo [OK] RELEASE folder created
echo.

:: ========================================================
:: 7. Копирование файлов
:: ========================================================
echo [6/6] Copying files to RELEASE...

:: Копирование исполняемых файлов
echo   - Copying executables...
copy "dist\FitnessBot.exe" "RELEASE\" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Failed to copy FitnessBot.exe
    set /a ERROR_COUNT+=1
    goto :error_exit
)

copy "dist\KeyGen.exe" "RELEASE\" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Failed to copy KeyGen.exe
    set /a ERROR_COUNT+=1
    goto :error_exit
)

:: Копирование дополнительных файлов
echo   - Copying additional files...
if exist "install_driver.bat" (
    copy "install_driver.bat" "RELEASE\" >nul 2>&1
    if errorlevel 1 (
        echo [WARNING] Failed to copy install_driver.bat
    )
) else (
    echo [WARNING] install_driver.bat not found, skipping...
)

if exist "Frame-14.ico" (
    copy "Frame-14.ico" "RELEASE\" >nul 2>&1
    if errorlevel 1 (
        echo [WARNING] Failed to copy Frame-14.ico
    )
) else (
    echo [WARNING] Frame-14.ico not found, skipping...
)

:: Копирование папки драйвера
echo   - Copying Interception driver files...
if exist "Interception" (
    xcopy /E /I /Y "Interception" "RELEASE\Interception" >nul 2>&1
    if errorlevel 1 (
        echo [WARNING] Failed to copy Interception folder
    ) else (
        echo [OK] Interception driver files copied
    )
) else (
    echo [WARNING] Interception folder not found, skipping...
)

echo [OK] All files copied successfully
echo.

:: ========================================================
:: 8. Создание инструкции
:: ========================================================
echo Creating README file...
(
    echo ==========================================
    echo       FITNESS CLICKER PRO - INSTALL
    echo ==========================================
    echo.
    echo 1. Right click "install_driver.bat" and Run as Administrator.
    echo    ^(Reboot your PC after installation!^)
    echo.
    echo 2. Run "FitnessBot.exe" to start the clicker.
    echo.
    echo ==========================================
    echo            FOR ADMINS ONLY
    echo ==========================================
    echo Run "KeyGen.exe" to generate license keys.
) > "RELEASE\READ_ME.txt"
if errorlevel 1 (
    echo [WARNING] Failed to create README file
) else (
    echo [OK] README file created
)
echo.

:: ========================================================
:: Успешное завершение
:: ========================================================
echo ========================================================
echo          BUILD COMPLETE!
echo ========================================================
echo.
echo Release files are in the "RELEASE" folder.
echo.
goto :end

:error_exit
echo.
echo ========================================================
echo          BUILD FAILED!
echo ========================================================
echo.
echo Errors encountered: %ERROR_COUNT%
echo Please check the messages above for details.
echo.
goto :end

:end
pause
endlocal
