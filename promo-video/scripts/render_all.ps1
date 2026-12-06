param(
    [ValidateSet("landscape", "vertical", "both")]
    [string]$Mode = "landscape"
)

$ErrorActionPreference = "Stop"
$promoDir = (Resolve-Path "$PSScriptRoot\..").Path
Push-Location $promoDir

$ffmpeg = (Get-ChildItem -Path "$promoDir\node_modules" -Filter "ffmpeg.exe" -Recurse | Select-Object -First 1).FullName
if (-not $ffmpeg) { throw "ffmpeg.exe not found in promo-video/node_modules" }

if (Test-Path "out\test-clip.mp4") { Remove-Item "out\test-clip.mp4" -Force }
New-Item -ItemType Directory -Force -Path "out\qa-frames" | Out-Null

function Render-Variant($compId, $silentName, $finalName) {
    Write-Host "Rendering $compId..."
    npx remotion render src/index.ts $compId "out\$silentName" --concurrency=4 --props='{"withAudio":false}'
    if ($LASTEXITCODE -ne 0) { throw "Remotion render failed for $compId" }

    Write-Host "Muxing audio into out\$finalName..."
    & $ffmpeg -y -i "out\$silentName" -i "public\audio\master-audio.mp3" -c:v copy -c:a aac -b:a 192k -movflags +faststart -shortest "out\$finalName"
    if ($LASTEXITCODE -ne 0) { throw "ffmpeg mux failed for $finalName" }
    Remove-Item "out\$silentName" -Force
}

if ($Mode -eq "landscape" -or $Mode -eq "both") {
    Render-Variant "SparkersPromo" "_landscape_silent.mp4" "sparkers-health-1080p.mp4"
}
if ($Mode -eq "vertical" -or $Mode -eq "both") {
    Render-Variant "SparkersPromoVertical" "_vertical_silent.mp4" "sparkers-health-vertical.mp4"
}

Pop-Location
