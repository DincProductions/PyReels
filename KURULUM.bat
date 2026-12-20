@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m unittest discover
if errorlevel 1 goto fail
echo Kurulum tamam. STUDIO.bat dosyasini acabilirsiniz.
pause
exit /b 0
:fail
echo Kurulum tamamlanamadi. Python ve internet baglantisini kontrol edin.
pause
exit /b 1
