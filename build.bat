@echo off
cd /d "%~dp0"
py -3 -m venv .venv || exit /b 1
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || exit /b 1
python -m PyInstaller --noconfirm --clean --windowed --workpath .venv/pyinstaller-work --distpath build --contents-directory tti_configurator_data --add-data "TTI-data.json;." --icon assets/brand/tti.ico --name TTI-Mission-Configurator --add-data "store-catalog.json;." --add-data "reference;reference" --add-data "assets;assets" app.py || exit /b 1
copy /Y README.pdf build\TTI-Mission-Configurator\README.pdf >nul || exit /b 1
set "PACKAGE=build\TTI-Mission-Configurator-Windows.zip"
python -m zipfile -c "%PACKAGE%.tmp" "build\TTI-Mission-Configurator" || exit /b 1
python -c "import zipfile, sys; z = zipfile.ZipFile(sys.argv[1]); sys.exit(z.testzip())" "%PACKAGE%.tmp" || exit /b 1
move /Y "%PACKAGE%.tmp" "%PACKAGE%" >nul || exit /b 1
echo Ready to share: %PACKAGE%
echo Built build\TTI-Mission-Configurator\TTI-Mission-Configurator.exe
