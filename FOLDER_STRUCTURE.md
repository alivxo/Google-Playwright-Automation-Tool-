# New Session Folder Structure

## How Artifacts Are Organized

Starting now, every test run creates **one organized folder** with everything from that run.

### Before (Old Way)
```
reports/
  ├── screenshots/
  │   ├── search_query_20260323_153000.png
  │   ├── search_query_20260323_153015.png
  │   ├── final_google.png
  │   └── ... (all accumulated here, hard to find)
  ├── videos/
  │   ├── test_1.webm
  │   ├── test_2.webm
  │   └── ... (mixed together)
  └── report_2026-03-23_15-30-45.html
  └── report_2026-03-20_10-15-22.html  (old reports mixed in)
```

### After (New Way) ✨
```
reports/
  run_2026-03-23_15-30-45/            ← ONE FOLDER PER RUN ✅
  │  ├── report.html                  ← All results in one report
  │  ├── screenshots/
  │  │  ├── search_query_20260323_153000.png
  │  │  ├── search_results_20260323_153005.png
  │  │  └── final_Google_Search.png
  │  └── videos/
  │     ├── test_search[Search box is visible].webm
  │     ├── test_search[User types a query].webm
  │     └── test_click[Click on result].webm
  │
  run_2026-03-22_14-20-15/            ← PREVIOUS RUN (stays available)
  │  ├── report.html
  │  ├── screenshots/
  │  └── videos/
  │
  └── run_2026-03-20_10-15-22/        ← OLDER RUN (kept for reference)
     ├── report.html
     ├── screenshots/
     └── videos/
```

## Benefits

| Feature | Before | After |
|---------|--------|-------|
| **Organization** | All mixed | One folder per run |
| **Finding screenshots** | Hundreds of files | Organized by run date |
| **Sharing results** | Had to zip multiple folders | Zip one folder = entire run |
| **Archiving** | Old runs deleted | All runs stay forever |
| **Duration** | 5+ minutes to find screenshots from a specific run | Instantly locate via folder name |

## File Naming Convention

**Run Folder Format:**
```
run_YYYY-MM-DD_HH-MM-SS
run_2026-03-23_15-30-45
↓       ↓  ↓  ↓  ↓  ↓
run_    year-month-day_hour-minute-second
```

**Examples:**
- `run_2026-03-23_15-30-45` = March 23, 2026 at 3:30 PM and 45 seconds
- `run_2026-03-01_08-15-22` = March 1, 2026 at 8:15 AM and 22 seconds

## Quick Navigation

### To view the latest run:
```powershell
.\view_report.ps1
```

### To find a specific run folder:
```powershell
# List all runs (sorted by date)
ls reports/ | Sort-Object LastWriteTime -Descending

# Or view in Explorer
explorer reports/
```

### To share results with a team:
```powershell
# Zip the entire run folder
Compress-Archive -Path reports/run_2026-03-23_15-30-45 `
                 -DestinationPath test-run-results.zip

# Share test-run-results.zip — contains everything
```

## What Goes Into Each Folder

### `report.html`
Self-contained HTML report with:
- ✅ Summary of all test results
- 📊 Pass/fail/skip statistics
- 📸 All screenshots (embedded inline)
- 📋 Test source code
- ❌ Error traces for failures
- ⏱️ Execution timing per test
- 🎬 Links to videos

### `screenshots/` folder
Contains PNG screenshots captured during tests:
- One image per test step
- Timestamped filenames (e.g., `search_query_20260323_153000.png`)
- Automatically wrapped in report.html
- You can also open them directly in any image viewer

### `videos/` folder
Contains WebM video recordings:
- One video per test
- Full walkthrough of each test's browser interactions
- Playable in browser (right-click → Play)
- Useful for debugging clicking or interaction issues

## Example Console Output

When tests complete, you'll see:
```
======================================================================
  📊  TEST RUN SESSION COMPLETE
  ✅ Total Tests: 12  |  Passed: 10  |  Failed: 1  |  Skipped: 1
  📁  Session Folder: C:\ASDE\googlePlaywright\reports\run_2026-03-23_15-30-45
  📄  Report: C:\ASDE\googlePlaywright\reports\run_2026-03-23_15-30-45\report.html
======================================================================
```

The console tells you exactly where everything is! 🎯
