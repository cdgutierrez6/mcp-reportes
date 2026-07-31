@echo off
echo ============================================
echo   MCP Reportes - Setup automatico
echo ============================================
echo.

python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python no encontrado. Instala desde python.org
    pause & exit /b 1
)

echo [OK] Python encontrado
python -m venv venv
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt

echo.
echo ============================================
echo   Setup completado!
echo ============================================
echo.
echo SIGUIENTE PASO: configura tus credenciales en el archivo .env
echo Ver README.md para instrucciones detalladas.
echo.
pause
