# Script to open the latest test run report

$reportsDir = "reports"

if (-not (Test-Path $reportsDir)) {
    Write-Host "Error: '$reportsDir' directory not found" -ForegroundColor Red
    exit 1
}

# Find the latest run_* folder
$latestRun = Get-ChildItem -Path $reportsDir -Directory -Filter "run_*" |
             Sort-Object LastWriteTime -Descending |
             Select-Object -First 1

if ($null -eq $latestRun) {
    Write-Host "No test run folders found in '$reportsDir'" -ForegroundColor Yellow
    Write-Host "Run: pytest tests/step_defs/ -v" -ForegroundColor Cyan
    exit 1
}

$reportPath = Join-Path -Path $latestRun.FullName -ChildPath "report.html"

if (-not (Test-Path $reportPath)) {
    Write-Host "Error: Report not found in '$($latestRun.FullName)'" -ForegroundColor Red
    exit 1
}

Write-Host "Opening latest test run report: $reportPath" -ForegroundColor Green
Write-Host "Run folder: $($latestRun.FullName)" -ForegroundColor Cyan
Start-Process $reportPath

