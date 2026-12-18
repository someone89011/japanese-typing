@echo off
setlocal
pushd "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>&1
if errorlevel 1 goto python
py -3 -m venv .venv
if not errorlevel 1 goto deps
:python
python -m venv .venv
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -c "import PySide6,pytest; from PySide6 import QtMultimedia,QtWidgets; assert PySide6.__version__=='6.9.3' and pytest.__version__=='8.4.2'" >nul 2>&1
if not errorlevel 1 goto start
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
:start
".venv\Scripts\python.exe" main.py
if errorlevel 1 goto fail
popd
exit /b 0
:fail
echo Check Python 3.10-3.13 x64, internet for first install, and folder permissions.
pause
popd
exit /b 1
