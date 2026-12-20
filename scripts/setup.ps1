# Windows setup:  powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

Write-Host "1/4 Creating the virtual environment (Python 3.12 if available)..."
if (Get-Command py -ErrorAction SilentlyContinue) { try { py -3.12 -m venv venv } catch { py -m venv venv } } else { python -m venv venv }

Write-Host "2/4 Installing packages (needs internet, 5-10 minutes)..."
& .\venv\Scripts\python.exe -m pip install --upgrade pip
& .\venv\Scripts\python.exe -m pip install -r backend\requirements.txt

Write-Host "3/4 Creating .env..."
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    $key = & .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
    (Get-Content .env) -replace "^SECRET_KEY=.*", "SECRET_KEY=$key" | Set-Content .env
    Write-Host "   .env created with a new SECRET_KEY. Open it and add your GEMINI_API_KEY."
} else { Write-Host "   .env already exists, left unchanged." }

Write-Host "4/4 Checking tools..."
& .\venv\Scripts\python.exe scripts\check_tools.py
Write-Host "`nDone. Start it with:  venv\Scripts\activate   then   python backend\wsgi.py"
