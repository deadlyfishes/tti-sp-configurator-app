@echo off
cd /d "%~dp0"
py -3 -m venv .venv || exit /b 1
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || exit /b 1
python -m scripts.windows_build || exit /b 1
echo Built build\TTI-Mission-Configurator\TTI-Mission-Configurator.exe
