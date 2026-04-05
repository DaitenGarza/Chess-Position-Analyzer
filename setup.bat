@echo off
title Chess Position Analyzer — Setup
echo.
echo  ========================================================
echo   Chess Position Analyzer  ^|  First-Time Setup
echo  ========================================================
echo.

cd /d "%~dp0"

REM ── 1. Create virtual environment ─────────────────────────────────────────
echo [1/4] Creating virtual environment...
python -m venv venv
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Install Python 3.10+ from python.org
    pause
    exit /b 1
)
echo       Done.
echo.

REM ── 2. Install dependencies ───────────────────────────────────────────────
echo [2/4] Installing Python packages...
venv\Scripts\pip install --quiet selenium pyautogui chess
echo       Done.
echo.

REM ── 3. Download ChromeDriver ──────────────────────────────────────────────
echo [3/4] Downloading ChromeDriver...

for /f "tokens=*" %%v in ('powershell -command "(Get-Item 'C:\Program Files\Google\Chrome\Application\chrome.exe').VersionInfo.FileVersion" 2^>nul') do set CHROME_VER=%%v
if "%CHROME_VER%"=="" (
    for /f "tokens=*" %%v in ('powershell -command "(Get-Item 'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe').VersionInfo.FileVersion" 2^>nul') do set CHROME_VER=%%v
)

echo       Chrome version: %CHROME_VER%

set CDN=https://storage.googleapis.com/chrome-for-testing-public
powershell -command ^
  "$url = '%CDN%/%CHROME_VER%/win64/chromedriver-win64.zip';" ^
  "Write-Host \"       Downloading: $url\";" ^
  "Invoke-WebRequest -Uri $url -OutFile 'chromedriver.zip' -UseBasicParsing;" ^
  "Expand-Archive -Path 'chromedriver.zip' -DestinationPath '.' -Force;" ^
  "Move-Item -Force 'chromedriver-win64\chromedriver.exe' 'chromedriver.exe';" ^
  "Remove-Item -Recurse -Force 'chromedriver-win64','chromedriver.zip'"

if not exist chromedriver.exe (
    echo [ERROR] ChromeDriver download failed.
    echo         Manual download: https://googlechromelabs.github.io/chrome-for-testing/
    pause
    exit /b 1
)
echo       Done.
echo.

REM ── 4. Finalize ──────────────────────────────────────────────────────────
echo [4/4] Finalizing...
echo %CHROME_VER% > .setup_done
echo       Done.
echo.

echo  ========================================================
echo   Setup complete! Run the analyzer with:  run.bat
echo  ========================================================
echo.
pause
