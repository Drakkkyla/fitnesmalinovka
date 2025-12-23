@echo off
set "url=https://github.com/oblitum/Interception/releases/download/v1.0.1/Interception.zip"
set "zipfile=Interception.zip"
set "folder=Interception"

if not exist "%zipfile%" (
    echo Downloading Interception driver...
    powershell -Command "Invoke-WebRequest -Uri '%url%' -OutFile '%zipfile%'"
)

if not exist "%folder%" (
    echo Unzipping...
    powershell -Command "Expand-Archive -Path '%zipfile%' -DestinationPath '%folder%' -Force"
)

echo.
echo ==========================================
echo INSTALLING INTERCEPTION DRIVER
echo ==========================================
echo.

:: Пробуем найти установщик в разных вложенных путях
if exist "%folder%\command line installer\install-interception.exe" (
    cd "%folder%\command line installer"
) else (
    if exist "%folder%\Interception\command line installer\install-interception.exe" (
        cd "%folder%\Interception\command line installer"
    ) else (
        echo ERROR: Could not find install-interception.exe
        echo Please check the Interception folder manually.
        pause
        exit /b
    )
)

install-interception.exe /install

echo.
echo ==========================================
echo DONE! NOW REBOOT YOUR PC!
echo ПОЖАЛУЙСТА, ПЕРЕЗАГРУЗИТЕ КОМПЬЮТЕР!
echo ==========================================
pause
