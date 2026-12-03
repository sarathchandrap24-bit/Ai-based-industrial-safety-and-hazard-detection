# Starts the whole IOTA system: camera + PPE detection + face recognition
# + gas/temperature monitoring + Telegram alerts + web dashboard.
#
# Usage (from the IOTA folder):   .\run_iota.ps1
# The Telegram token is asked for at each start and is not saved to disk.

param([string]$Token = "")

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

if ($Token) {
    $env:TELEGRAM_TOKEN = $Token.Trim()
} else {
    $env:TELEGRAM_TOKEN = (Read-Host "Paste the Telegram bot token and press Enter").Trim()
}

$env:TELEGRAM_CHAT_ID = "8000826794"

# Check the token before starting (prints the bot name only, never the token)
Write-Host ("Token length received: " + $env:TELEGRAM_TOKEN.Length + " characters")
try {
    $me = Invoke-RestMethod -Uri "https://api.telegram.org/bot$($env:TELEGRAM_TOKEN)/getMe" -TimeoutSec 10
    Write-Host ("Telegram OK. Bot: @" + $me.result.username) -ForegroundColor Green
} catch {
    Write-Host "Telegram token check FAILED. Alerts will not be sent. Paste the token again." -ForegroundColor Red
}

Write-Host ""
Write-Host "Starting IOTA. Dashboard: http://127.0.0.1:5000  (Ctrl+C to stop)" -ForegroundColor Yellow
Write-Host ""

& ".\venv\Scripts\python.exe" -u dashboard.py
