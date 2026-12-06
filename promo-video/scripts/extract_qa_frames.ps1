param(
    [string]$VideoPath = "out\sparkers-health-1080p.mp4",
    [string]$OutDir = "out\qa-frames"
)

$ErrorActionPreference = "Stop"
$promoDir = (Resolve-Path "$PSScriptRoot\..").Path
Push-Location $promoDir

$ffmpeg = (Get-ChildItem -Path "$promoDir\node_modules" -Filter "ffmpeg.exe" -Recurse | Select-Object -First 1).FullName
$ffprobe = (Get-ChildItem -Path "$promoDir\node_modules" -Filter "ffprobe.exe" -Recurse | Select-Object -First 1).FullName

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Write-Host "=== FFprobe Stream Summary ==="
& $ffprobe -v error -show_entries format=duration,size,bit_rate -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,channels -of default=noprint_wrappers=1 $VideoPath

$stamps = @(
    @{ name = "01_hook_start"; t = "00:00:00.800" },
    @{ name = "01_hook_mid"; t = "00:00:02.500" },
    @{ name = "02_problem_cut"; t = "00:00:04.200" },
    @{ name = "02_problem_mid"; t = "00:00:06.800" },
    @{ name = "03_solution_cut"; t = "00:00:09.250" },
    @{ name = "03_solution_mid"; t = "00:00:11.800" },
    @{ name = "04_feat1_cut"; t = "00:00:14.250" },
    @{ name = "04_feat1_mid"; t = "00:00:17.200" },
    @{ name = "05_feat2_cut"; t = "00:00:20.250" },
    @{ name = "05_feat2_whatif"; t = "00:00:24.200" },
    @{ name = "06_feat3_cut"; t = "00:00:26.250" },
    @{ name = "06_feat3_hindi"; t = "00:00:29.500" },
    @{ name = "06_feat3_settings"; t = "00:00:31.200" },
    @{ name = "07_arch_cut"; t = "00:00:32.250" },
    @{ name = "07_arch_mid"; t = "00:00:34.500" },
    @{ name = "08_close_cut"; t = "00:00:36.250" },
    @{ name = "08_close_mid"; t = "00:00:38.800" }
)

foreach ($s in $stamps) {
    $outPng = Join-Path $OutDir "$($s.name).png"
    & $ffmpeg -y -ss $s.t -i $VideoPath -frames:v 1 $outPng 2>$null
}

Write-Host "Extracted $($stamps.Count) QA frames into $OutDir"
Pop-Location
