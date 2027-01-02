@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist python\python.exe goto fehlt
start "MS45.2 Tuner" python\python.exe tuner.py --demo --fenster %*
exit /b
:fehlt
echo Bitte zuerst das ganze ZIP entpacken, dann diese Datei im entpackten Ordner starten.
echo Please extract the whole ZIP first, then start this file in the extracted folder.
pause
