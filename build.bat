@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" py -3 -m venv .venv || exit /b 1
"%PY%" -m pip install -r requirements.txt pyinstaller==6.22.3 || exit /b 1
"%PY%" -m PyInstaller --onefile --windowed --name birthday_app --icon assets/icons/run.ico --add-data "assets;assets" --collect-all customtkinter birthday_app.py || exit /b 1
