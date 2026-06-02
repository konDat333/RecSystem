$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot
$env:PYTHONPATH = $ProjectRoot
$env:RECSYSTEM_API_URL = "http://127.0.0.1:8000"

Write-Host "Starting Streamlit UI..."
& .\.venv\Scripts\streamlit run streamlit_app.py
