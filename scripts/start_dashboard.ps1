# Starts the PSX AI API and dashboard in two PowerShell windows, then opens the browser.
# Usage (from the project folder):  powershell -ExecutionPolicy Bypass -File scripts\start_dashboard.ps1

$root = Split-Path -Parent $PSScriptRoot

Start-Process powershell -ArgumentList '-NoExit', '-Command', "Set-Location '$root'; .\.venv\Scripts\psx-api.exe"
Start-Process powershell -ArgumentList '-NoExit', '-Command', "Set-Location '$root\frontend'; npm run dev"

# Give both servers a few seconds to start, then open the dashboard.
Start-Sleep -Seconds 6
Start-Process "http://localhost:5173"
