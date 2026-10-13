@echo off
title Compilador de TascaMaster (.EXE) para Windows
color 0B
cls
echo ======================================================================
echo           COMPILADOR AUTOMATICO DE TASCAMASTER PARA WINDOWS (.EXE)
echo ======================================================================
echo.

:: 1. Verificar si Python esta disponible en Windows
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] No se detecto Python instalado o no esta agregado al PATH.
    echo.
    echo Solucion:
    echo 1. Descarga Python desde https://www.python.org/downloads/
    echo 2. Al instalarlo, marca la casilla "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

echo [1/3] Instalando dependencias necesarias (ttkbootstrap, Pillow, openpyxl, pyinstaller)...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Error al instalar librerias requeridas.
    pause
    exit /b 1
)

echo.
echo [2/3] Generando ejecutable nativo para Windows (.exe)...
pyinstaller --clean --noconfirm TascaMaster.spec
if %errorlevel% neq 0 (
    echo.
    echo [AVISO] Intentando compilacion modo OneFile...
    pyinstaller --clean --noconfirm TascaMaster_OneFile.spec
)

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Ocurrio un problema durante la compilacion.
    pause
    exit /b 1
)

echo.
echo [3/3] Finalizando proceso...
echo.
echo ======================================================================
echo    COMPILACION EXITOSA!
echo.
echo    Tu aplicacion de Windows esta lista en la carpeta:
echo       dist\TascaMaster\TascaMaster.exe
echo.
echo    Puedes copiar esa carpeta a cualquier computadora con Windows
echo    y funcionara sin necesidad de tener Python instalado.
echo ======================================================================
echo.
pause
