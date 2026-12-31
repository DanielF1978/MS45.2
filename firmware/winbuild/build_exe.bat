@echo off
REM Einmalig unter Windows ausfuehren, baut tuner.exe.
REM Braucht einmalig Python (https://www.python.org/, beim Installieren "Add to PATH" ankreuzen).
cd /d "%~dp0\.."
python -m pip install --upgrade pyserial pyinstaller
pyinstaller --noconfirm tuner.spec
echo.
echo Fertig: dist\tuner.exe
pause
