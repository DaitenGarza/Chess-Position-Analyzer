@echo off
title Chess Position Analyzer
cd /d "%~dp0"

echo.
echo  ========================================================
echo   Chess Position Analyzer
echo  ========================================================
echo.

REM ── Preflight checks ──────────────────────────────────────────────────────
if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Run setup.bat first.
    pause & exit /b 1
)

if not exist "chromedriver.exe" (
    echo [ERROR] chromedriver.exe not found. Run setup.bat first.
    pause & exit /b 1
)

REM ── Instructions ──────────────────────────────────────────────────────────
echo  The analyzer will open Chrome and navigate to Chess.com.
echo.
echo  -------------------------------------------------------
echo   1. Log into your Chess.com account
echo   2. Start or navigate to a game
echo   3. The analyzer will detect the board automatically
echo   4. Press Ctrl+C in this window to stop
echo  -------------------------------------------------------
echo.
echo Press ENTER to launch...
set /p DUMMY=

REM ── Launch ────────────────────────────────────────────────────────────────
echo.
echo Starting Chess Position Analyzer...
echo.

venv\Scripts\python.exe run.py %*

echo.
echo Analyzer stopped.
pause
