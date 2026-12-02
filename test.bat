@echo off
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo Virtual environment activation failed
    exit /b 1
)
python randQRgen.py