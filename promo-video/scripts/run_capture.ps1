$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$backendPy = Join-Path $root "backend\.venv\Scripts\python.exe"
$frontendDir = Join-Path $root "frontend"
$promoDir = Join-Path $root "promo-video"

$beProc = Start-Process -FilePath $backendPy -ArgumentList "-m", "uvicorn", "app.main:app", "--port", "8000" -WorkingDirectory (Join-Path $root "backend") -PassThru -WindowStyle Hidden
$feProc = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev", "--", "--port", "5173" -WorkingDirectory $frontendDir -PassThru -WindowStyle Hidden

try {
    for ($i = 0; $i -lt 30; $i++) {
        try {
            $r1 = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/models" -UseBasicParsing -TimeoutSec 2
            $r2 = Invoke-WebRequest -Uri "http://localhost:5173" -UseBasicParsing -TimeoutSec 2
            if ($r1.StatusCode -eq 200 -and $r2.StatusCode -eq 200) { break }
        } catch {
            Start-Sleep -Milliseconds 1000
        }
    }
    Push-Location $promoDir
    node scripts/capture_screenshots.mjs
    Pop-Location
} finally {
    if ($feProc -and !$feProc.HasExited) { taskkill /PID $feProc.Id /T /F | Out-Null }
    if ($beProc -and !$beProc.HasExited) { taskkill /PID $beProc.Id /T /F | Out-Null }
}
