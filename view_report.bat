@echo off
REM This batch file opens the latest test run report

setlocal enabledelayedexpansion

set REPORTS_DIR=reports

if not exist %REPORTS_DIR% (
    echo Error: %REPORTS_DIR% directory not found
    pause
    exit /b 1
)

REM Find the latest run_* folder
for /f "delims=" %%A in ('dir /b /o-d "%REPORTS_DIR%\run_*" 2^>nul') do (
    set LATEST_RUN=%REPORTS_DIR%\%%A
    goto :open_report
)

echo No test run folders found in %REPORTS_DIR%
echo Run: pytest tests/step_defs/ -v
pause
exit /b 1

:open_report
set REPORT_FILE=%LATEST_RUN%\report.html

if not exist %REPORT_FILE% (
    echo Error: Report not found in %LATEST_RUN%
    pause
    exit /b 1
)

echo Opening latest test run report: %REPORT_FILE%
start "" "%REPORT_FILE%"

