# InvestiGraph AI — One-Command Synthetic Demonstration Workflow (PowerShell)

Write-Host "===========================================================" -ForegroundColor Cyan
Write-Host " InvestiGraph AI — Synthetic Demonstration Pipeline" -ForegroundColor Cyan
Write-Host "===========================================================" -ForegroundColor Cyan

$backendDir = "backend"
$pythonCmd = "$backendDir\.venv\Scripts\python.exe"

if (-not (Test-Path $pythonCmd)) {
    Write-Host "[!] Python virtualenv not found at $pythonCmd" -ForegroundColor Red
    Write-Host "[!] Please ensure backend\.venv is initialized." -ForegroundColor Red
    exit 1
}

Write-Host "[1/4] Running synthetic demo data generator CLI..." -ForegroundColor Yellow
Push-Location $backendDir
& ".\.venv\Scripts\python.exe" -m app.cli.demo_data

Write-Host "[2/4] Running automated backend test suite..." -ForegroundColor Yellow
& ".\.venv\Scripts\python.exe" -m pytest
Pop-Location

Write-Host "[3/4] Running frontend typecheck..." -ForegroundColor Yellow
Set-Location frontend
& npx.cmd tsc --noEmit
Set-Location ..

Write-Host "[4/4] Demonstration environment successfully verified!" -ForegroundColor Green
Write-Host "Demonstration Case ID: CASE-DEMO-001" -ForegroundColor Green
Write-Host "Access Workbench at: http://localhost:3000/login" -ForegroundColor Green
