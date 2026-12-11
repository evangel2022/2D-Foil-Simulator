@echo off
REM ===================================================================
REM  2D FOIL - Dimensional Reduction Simulation
REM  Investor demo launcher (Windows)
REM
REM  Starts the local demo server and opens the workbench in the
REM  default browser.  No installation, no network access required.
REM ===================================================================
setlocal
cd /d "%~dp0"

set PORT=8777
set HOST=127.0.0.1
set URL=http://%HOST%:%PORT%/

echo.
echo   ============================================================
echo    2D FOIL  -  Dimensional Reduction Simulation
echo    Phenomenological effective-dimension model
echo   ============================================================
echo.

REM --- locate a Python 3 interpreter ------------------------------
set PY=
where py >nul 2>nul && set PY=py -3.14
if "%PY%"=="" (
  where python >nul 2>nul && set PY=python
)
if "%PY%"=="" (
  echo   [ERROR] Python 3 was not found on PATH.
  echo           Install Python 3.14 or run with an absolute path.
  echo.
  pause
  exit /b 1
)

REM --- start the server -------------------------------------------
echo   Starting local server on %URL% ...
start "2D FOIL server" /min cmd /c "%PY% demo\server.py"

REM --- give it a moment, then open the browser --------------------
timeout /t 3 /nobreak >nul
start "" "%URL%"

echo.
echo   Workbench opened in your browser.
echo   If it did not open, visit:  %URL%
echo.
echo   To stop: close the "2D FOIL server" window.
echo.
timeout /t 6 /nobreak >nul
exit /b 0
