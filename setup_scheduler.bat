@echo off
setlocal EnableDelayedExpansion

echo.
echo ============================================================
echo   Job Finder - Windows Task Scheduler Setup
echo ============================================================
echo.
echo   Task 1: Scan for jobs every 8 hours (starts at 08:00)
echo   Task 2: Start HTTP server on every login
echo.

:: --- Find Python executable ---
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH.
    echo         Install Python from python.org and try again.
    pause & exit /b 1
)
for /f "delims=" %%i in ('where python') do set PYTHON=%%i

:: --- Project directory (same folder as this .bat file) ---
set PROJECT=%~dp0
set MAIN=%PROJECT%main.py
set SERVE=%PROJECT%serve.py

echo   Python found at: %PYTHON%
echo   Project folder:  %PROJECT%
echo.

:: ---------------------------------------------------------------
:: Task 1: Run scan every 8 hours
:: ---------------------------------------------------------------
echo [1/2] Creating task: JobFinder_Scan...
schtasks /create ^
  /tn "JobFinder_Scan" ^
  /tr "\"%PYTHON%\" \"%MAIN%\"" ^
  /sc hourly /mo 8 /st 08:00 ^
  /rl highest ^
  /f >nul 2>&1

if %errorlevel% equ 0 (
    echo       OK - Scan will run every 8 hours.
) else (
    echo       [!] Failed. Right-click setup_scheduler.bat and run as Administrator.
)

:: ---------------------------------------------------------------
:: Task 2: Start HTTP server on login
:: ---------------------------------------------------------------
echo.
echo [2/2] Creating task: JobFinder_Serve (HTTP server on login)...
schtasks /create ^
  /tn "JobFinder_Serve" ^
  /tr "\"%PYTHON%\" \"%SERVE%\"" ^
  /sc onlogon ^
  /rl highest ^
  /f >nul 2>&1

if %errorlevel% equ 0 (
    echo       OK - Server will start on every login.
) else (
    echo       [!] Failed. Run as Administrator.
)

:: ---------------------------------------------------------------
:: Start the HTTP server now (in background)
:: ---------------------------------------------------------------
echo.
echo Starting HTTP server in background...
start "JobFinder Server" /min "%PYTHON%" "%SERVE%"
timeout /t 2 /nobreak >nul

:: ---------------------------------------------------------------
:: Open the report in browser
:: ---------------------------------------------------------------
echo Opening report at http://localhost:8765/job_report.html
start http://localhost:8765/job_report.html

echo.
echo ============================================================
echo   Setup complete!
echo.
echo   Report URL:      http://localhost:8765/job_report.html
echo   Network URL:     http://YOUR_LOCAL_IP:8765/job_report.html
echo   Manual scan:     python main.py
echo   Stop tasks:      Open Task Scheduler, delete JobFinder_Scan
echo                    and JobFinder_Serve
echo ============================================================
echo.
pause
