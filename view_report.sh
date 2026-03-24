#!/bin/bash
# Script to open the latest test run report

REPORTS_DIR="reports"

if [ ! -d "$REPORTS_DIR" ]; then
    echo "Error: '$REPORTS_DIR' directory not found"
    exit 1
fi

# Find the latest run_* folder
LATEST_RUN=$(ls -td "$REPORTS_DIR"/run_* 2>/dev/null | head -1)

if [ -z "$LATEST_RUN" ]; then
    echo "No test run folders found in '$REPORTS_DIR'"
    echo "Run: pytest tests/step_defs/ -v"
    exit 1
fi

REPORT_FILE="$LATEST_RUN/report.html"

if [ ! -f "$REPORT_FILE" ]; then
    echo "Error: Report not found in '$LATEST_RUN'"
    exit 1
fi

echo "Opening latest test run report: $REPORT_FILE"
echo "Run folder: $LATEST_RUN"

# Try different methods to open the file
if command -v xdg-open &> /dev/null; then
    xdg-open "$REPORT_FILE"
elif command -v open &> /dev/null; then
    open "$REPORT_FILE"
else
    echo "Please open this file manually: $REPORT_FILE"
fi

