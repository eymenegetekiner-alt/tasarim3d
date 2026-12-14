@echo off
title Python and Pip Setup

choice /C YN /M "Do You Want Install Python"
if not errorlevel 2 (
    winget install -e --id Python.Python.3.12 --scope machine --accept-package-agreements --accept-source-agreements
)

echo.
choice /C YN /M "Do You Want Download Pip's"
if not errorlevel 2 (
    py -m pip install --upgrade pip
    py -m pip install pygame numpy pillow pysdl2-dll
)

echo.
echo Done!
pause