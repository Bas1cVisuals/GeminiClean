@echo off
setlocal
cd /d "%~dp0"

set VER=0.2.0-alpha
echo Building AI Meta Chopper v%VER% ...

python -m PyInstaller ^
  --noconfirm --clean --onefile --windowed ^
  --name "AI-Meta-Chopper-Portable-v%VER%" ^
  --icon "assets\icon.ico" ^
  --add-data "assets;assets" ^
  --exclude-module scipy ^
  --exclude-module matplotlib ^
  --exclude-module tkinter ^
  main.py

if errorlevel 1 (
  echo PyInstaller build failed.
  exit /b 1
)

set ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
if exist "%ISCC%" (
  echo Building Setup installer with Inno Setup 6 ...
  "%ISCC%" "installer\GeminiClean.iss"
) else (
  echo Inno Setup 6 not found at %ISCC% — skipping installer.
)

echo Done! Output in dist\ and installer\output\
