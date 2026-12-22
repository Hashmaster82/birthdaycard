@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || goto fail

if exist "dist\birthday_app.exe" (
    start "" "dist\birthday_app.exe" || goto fail
    exit /b 0
)

set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
python -m venv .venv || py -3 -m venv .venv || goto fail

:check
"%PY%" -c "import customtkinter, openpyxl, defusedxml; from PIL import Image, ImageDraw, ImageFont, ImageTk" 2>nul
if errorlevel 1 (
    echo Установка зависимостей...
    "%PY%" -m pip install -r requirements.txt || goto fail
)
"%PY%" birthday_app.py || goto fail
exit /b 0

:fail
echo Не удалось запустить программу. Подробности выше.
pause
exit /b 1
