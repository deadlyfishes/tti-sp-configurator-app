@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv || exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || exit /b 1
".venv\Scripts\python.exe" -m scripts.windows_build || exit /b 1
echo Built build\TTI-Mission-Configurator\TTI-Mission-Configurator.exe
