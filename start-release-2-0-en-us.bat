@echo off
cd /d "%~dp0"
python -m pip install numpy pillow pysdl2-dll
echo Please Download Python
winget install -e --id Python.Python.3.13
echo Python Downloaded
start Design3D.exe
pause
