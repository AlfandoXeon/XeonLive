@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo   XeonLive - Windows Build Script (PyInstaller onedir)
echo ========================================================
echo.

cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan di PATH. Install Python 3.10+ terlebih dahulu.
    pause
    exit /b 1
)

python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo [INFO] PyInstaller belum terpasang. Memasang PyInstaller...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo [ERROR] Gagal memasang PyInstaller.
        pause
        exit /b 1
    )
)

if not exist "icon\icon.ico" (
    echo [INFO] Membuat icon\icon.ico dari icon.png...
    python -c "from pathlib import Path; from PIL import Image; src = Path('xeonlive/static/img/icon.png'); src = src if src.exists() else Path('icon/icon.png'); Image.open(src).convert('RGBA').save('icon/icon.ico', format='ICO', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
    if errorlevel 1 (
        echo [ERROR] Gagal membuat icon.ico.
        pause
        exit /b 1
    )
)

echo [INFO] Membersihkan hasil build lama...
if exist "build" rmdir /s /q "build"
if exist "dist\XeonLive" rmdir /s /q "dist\XeonLive"
if exist "XeonLive.spec" del /q "XeonLive.spec"

echo [INFO] Memulai build PyInstaller (onedir + windowed)...
python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onedir ^
    --windowed ^
    --name "XeonLive" ^
    --icon "icon\icon.ico" ^
    --add-data "xeonlive\views;xeonlive\views" ^
    --add-data "xeonlive\static;xeonlive\static" ^
    --add-data "icon\icon.png;icon" ^
    --add-data "icon\icon.ico;icon" ^
    --collect-submodules "xeonlive" ^
    --hidden-import "jinja2.ext" ^
    --hidden-import "werkzeug.serving" ^
    --hidden-import "qrcode.image.pil" ^
    --exclude-module "tkinter" ^
    --exclude-module "unittest" ^
    --exclude-module "PySide6.QtWebEngine" ^
    --exclude-module "PySide6.QtWebEngineCore" ^
    --exclude-module "PySide6.QtWebEngineWidgets" ^
    --exclude-module "PySide6.Qt3DCore" ^
    --exclude-module "PySide6.Qt3DRender" ^
    --exclude-module "PySide6.QtMultimedia" ^
    --exclude-module "PySide6.QtMultimediaWidgets" ^
    --exclude-module "PySide6.QtQml" ^
    --exclude-module "PySide6.QtQuick" ^
    --exclude-module "PySide6.QtQuickWidgets" ^
    --exclude-module "PySide6.QtCharts" ^
    --exclude-module "PySide6.QtPdf" ^
    --exclude-module "PySide6.QtSql" ^
    "run.py"

if errorlevel 1 (
    echo.
    echo [ERROR] Build gagal. Periksa pesan error di atas.
    pause
    exit /b 1
)

echo.
echo [INFO] Menyalin README.md ke folder distribusi...
if exist "README.md" copy /y "README.md" "dist\XeonLive\README.md" >nul

echo.
echo ========================================================
echo   BUILD BERHASIL!
echo   Output : dist\XeonLive\XeonLive.exe
echo   Catatan: Bagikan seluruh folder dist\XeonLive ke PC
echo            Windows lain. config.json ^& log.json akan
echo            otomatis dibuat di sebelah XeonLive.exe.
echo ========================================================
echo.
if "%XEONLIVE_NO_PAUSE%"=="" pause
exit /b 0
