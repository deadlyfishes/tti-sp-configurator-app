@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || goto failed
)
".venv\Scripts\python.exe" -m scripts.windows_build --run %*
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
echo Could not start the Configurator. Check the error above.
if not defined CI pause
exit /b 1
