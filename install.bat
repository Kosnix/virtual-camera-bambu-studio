@echo off
rem Installs or updates Virtual Camera Bambu Studio on Windows, adds a shortcut and starts it.
rem Your history and access code are kept.
setlocal
set "URL=https://github.com/Kosnix/virtual-camera-bambu-studio/archive/refs/heads/main.zip"
set "DIR=%APPDATA%\SuiviBambu"
set "TMPD=%TEMP%\virtual-camera-%RANDOM%"

set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python 3.9 or later is needed. Install it, then run this again:
  echo   winget install -e --id Python.Python.3.13
  pause
  exit /b 1
)

echo Installing in %DIR%
mkdir "%TMPD%" 2>nul
curl.exe -fsSL -o "%TMPD%\vc.zip" "%URL%" || goto failed
"%SystemRoot%\System32\tar.exe" -xf "%TMPD%\vc.zip" -C "%TMPD%" --strip-components 1 || goto failed
if not exist "%DIR%" mkdir "%DIR%"
for %%F in (suivi.py page.html langues.json printer.cer icon.ico) do copy /y "%TMPD%\%%F" "%DIR%\" >nul || goto failed
rmdir /s /q "%TMPD%"
(
  echo @echo off
  echo %PY% "%%~dp0suivi.py" %%*
  echo if errorlevel 1 pause
) > "%DIR%\start.bat"
powershell -NoProfile -Command "$w = New-Object -ComObject WScript.Shell; $s = $w.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Virtual Camera Bambu Studio.lnk'); $s.TargetPath = $env:DIR + '\start.bat'; $s.WorkingDirectory = $env:DIR; $s.IconLocation = $env:DIR + '\icon.ico'; $s.Save()" || goto failed
echo Shortcut added to the desktop.
if not defined NO_START call "%DIR%\start.bat"
exit /b 0

:failed
echo Installation failed. Check your internet connection and try again.
pause
exit /b 1
