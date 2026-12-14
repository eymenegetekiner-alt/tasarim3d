@echo off
cd /d "%~dp0"
python -m pip install numpy pillow pysdl2-dll
start tasarim.exe
echo Please Wait 5 Sec
timeout 5
pause
