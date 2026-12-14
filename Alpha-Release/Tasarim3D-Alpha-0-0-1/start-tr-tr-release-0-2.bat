@echo off
cd /d "%~dp0"
python -m pip install numpy pillow pysdl2-dll
start Tasarim3D.exe
echo Lutfen Acilmasini Bekle...
timeout 5
echo Acildi Eger Acilmadiysa python.org den
echo python u indirip tekrar dene
echo olmazsa yonetici olarak calistirma!
pause
