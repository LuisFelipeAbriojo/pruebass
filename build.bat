@echo off
REM Compila Gatitos Saltarines en un solo .exe (queda en la carpeta dist\)
python -m pip install pygame-ce pyinstaller
python gatitos.py --icon icon.ico
python -m PyInstaller --noconfirm --onefile --windowed --name GatitosSaltarines --icon icon.ico gatitos.py
echo.
echo Listo: dist\GatitosSaltarines.exe
pause
