$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot\..\..").Path
$backendPy = Join-Path $root "backend\.venv\Scripts\python.exe"
$frontendDir = Join-Path $root "frontend"
$presDir = Join-Path $root "presentation"

$ffmpeg = (Get-ChildItem -Path (Join-Path $root "promo-video\node_modules") -Filter "ffmpeg.exe" -Recurse | Select-Object -First 1).FullName

# Extract poster frame from sparkers-health-1080p.mp4 (2.5s = Hook frame)
& $ffmpeg -y -ss 00:00:02.500 -i (Join-Path $root "promo-video\out\sparkers-health-1080p.mp4") -frames:v 1 -vf "scale=1280:-1" (Join-Path $presDir "assets\video_poster.jpg") 2>$null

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
    Push-Location $presDir
    node scripts/capture_deck_screens.mjs
    Pop-Location
} finally {
    if ($feProc -and !$feProc.HasExited) { taskkill /PID $feProc.Id /T /F | Out-Null }
    if ($beProc -and !$beProc.HasExited) { taskkill /PID $beProc.Id /T /F | Out-Null }
}
