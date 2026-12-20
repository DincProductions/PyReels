@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m pyreels.town.studio
) else (
  python -m pyreels.town.studio
)
if errorlevel 1 (
  echo Python 3.12 ve paketleri kontrol edin. README_TR.md dosyasina bakin.
  pause
)
