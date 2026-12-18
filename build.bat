@echo off
cd /d "%~dp0"
py -3 -m venv .venv || exit /b 1
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || exit /b 1
python -m PyInstaller --noconfirm --clean --windowed --icon assets/brand/tti.ico --name TTI-Mission-Configurator --add-data "store-catalog.json;." --add-data "reference;reference" --add-data "assets;assets" app.py || exit /b 1
copy /Y TTI-data.json dist\TTI-Mission-Configurator\TTI-data.json >nul || exit /b 1
echo Built dist\TTI-Mission-Configurator\TTI-Mission-Configurator.exe
