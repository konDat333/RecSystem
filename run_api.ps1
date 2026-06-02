$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$env:PYTHONPATH = $ProjectRoot

Write-Host "Seeding database..."
& .\.venv\Scripts\python .\scripts\seed_movies.py

Write-Host "Starting API on http://127.0.0.1:8000"
& .\.venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
