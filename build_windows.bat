@echo off
rem Rebuilds "QR Studio.exe" on Windows. Needs Python 3.9+ installed.
cd /d "%~dp0"
py -m venv .venv || goto :failed
.venv\Scripts\python -m pip install -r requirements.txt pyinstaller || goto :failed
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onefile --windowed --name "QR Studio" --collect-data customtkinter --icon icon.ico --add-data "icon.ico;." app.py || goto :failed
echo Done: dist\QR Studio.exe
pause
exit /b 0
:failed
echo Build failed.
pause
exit /b 1
