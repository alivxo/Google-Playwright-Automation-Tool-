# Consolidated Test Reporting with Session Folders

## Overview

Every time you run tests with `pytest`, a **timestamped session folder** is automatically created under `reports/`. This folder contains **all artifacts for that test run** in one organized place:

```
reports/
  run_2026-03-23_15-30-45/        ← One folder per test session
    ├── report.html              ← Single consolidated HTML report
    ├── screenshots/
    │   ├── search_results_20260323_153045.png
    │   ├── final_Google_Search.png
    │   └── ...
    └── videos/
        ├── test_search[Search box is visible].webm
        ├── test_click[Click on result].webm
        └── ...
```

## How It Works

1. **Session Folder Created**: When tests start, `reports/run_YYYY-MM-DD_HH-MM-SS/` is created
2. **All Artifacts Organized**: Screenshots, videos, and report go into this folder
3. **One Report Per Run**: A single `report.html` file contains all test results
4. **Automatic Cleanup**: Each run produces a new timestamped folder (old runs stay intact)

## Running Tests

```powershell
# Setup (one-time)
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium

# Run all tests
pytest tests/step_defs/ -v
```

## Example Output

```
======================================================================
  📊  TEST RUN SESSION COMPLETE
  ✅ Total Tests: 12  |  Passed: 10  |  Failed: 1  |  Skipped: 1
  📁  Session Folder: C:\ASDE\googlePlaywright\reports\run_2026-03-23_15-30-45
  📄  Report: C:\ASDE\googlePlaywright\reports\run_2026-03-23_15-30-45\report.html
======================================================================
```

## Viewing the Report

### Option 1: Use Convenience Scripts (Recommended)

**Command Prompt:**
```cmd
view_report.bat
```

**PowerShell:**
```powershell
.\view_report.ps1
```

**Bash/Git Bash:**
```bash
./view_report.sh
```

These scripts automatically find and open the latest run folder's report.

### Option 2: Manual Navigation

1. Open the session folder from the console output
2. Double-click `report.html` to open in your browser

### Option 3: Direct Path

```powershell
start reports/run_YYYY-MM-DD_HH-MM-SS/report.html
```

## Report Features

- **Summary Statistics**: Total, passed, failed, skipped counts
- **Progress Bar**: Visual representation of pass/fail ratio
- **Filter Buttons**: Show only Passed/Failed/Skipped tests
- **Expand/Collapse**: Click test cards to reveal details
- **Screenshots**: Embedded in the report, click to zoom
- **Source Code**: View the exact test code that ran
- **Error Details**: Full tracebacks for failures
- **Walk-Through Videos**: Play recorded test videos

## Session Folder Structure

```
run_2026-03-23_15-30-45/
├── report.html                    ← Open this file in browser
├── screenshots/
│   ├── search_query_20260323_153000.png
│   ├── search_results_20260323_153005.png
│   ├── final_Google_Search.png
│   └── ...
└── videos/
    ├── test_search[Search box is visible].webm
    ├── test_search[User types a query].webm
    ├── test_click[Click on result].webm
    └── ...
```

## Benefits

✅ **Organized**: All artifacts for a run are grouped together
✅ **Time-Stamped**: Each run is clearly labeled with date/time
✅ **Portable**: Share an entire run folder with teammates
✅ **Searchable**: Easy to find runs by date/time
✅ **Non-Destructive**: Old runs stay available for review

## Viewing Past Runs

Session folders are never deleted, so you can review any past test run:

```powershell
# View all past runs
ls reports/
# Output: run_2026-03-20_10-30-15, run_2026-03-21_14-15-23, run_2026-03-23_15-30-45

# Open any specific run
start reports/run_2026-03-20_10-30-15/report.html
```

## Tips

- **Zip a folder for sharing**: `Compress-Archive -Path reports/run_2026-03-23_15-30-45 -DestinationPath test-run.zip`
- **View all screenshots**: Open the `screenshots/` subfolder in Windows Explorer
- **Play videos**: Videos are recorded in WebM format, playable in any modern browser
- **Permalink**: The report and videos are self-contained — no external dependencies

