$ErrorActionPreference = "Stop"
$presDir = (Resolve-Path "$PSScriptRoot\..").Path
$qaDir = Join-Path $presDir "_qa_slides"
New-Item -ItemType Directory -Force -Path $qaDir | Out-Null

# Load presentation TTF fonts into session GDI before PowerPoint exports PDF
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class SessionFont {
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
    public static extern int AddFontResourceExW(string lpszFilename, uint fl, IntPtr pdv);
}
"@
Get-ChildItem (Join-Path $presDir "fonts\*.ttf") | ForEach-Object {
    [SessionFont]::AddFontResourceExW($_.FullName, 0x10, [IntPtr]::Zero) | Out-Null
}

$pp = New-Object -ComObject PowerPoint.Application
try {
    foreach ($base in @("Sparkers_Health_with_video", "Sparkers_Health_no_video")) {
        $pptxPath = Join-Path $presDir "$base.pptx"
        $pdfPath = Join-Path $presDir "$base.pdf"
        $doc = $pp.Presentations.Open($pptxPath, $true, $false, $false)
        try {
            # 32 = ppSaveAsPDF
            $doc.SaveAs($pdfPath, 32)
            Write-Host "Exported $base.pdf"
        } finally {
            $doc.Close()
        }

        $outSub = Join-Path $qaDir $base
        New-Item -ItemType Directory -Force -Path $outSub | Out-Null
        Get-ChildItem $outSub -Filter "*.png" | Remove-Item -Force
        pdftoppm -png -r 140 $pdfPath (Join-Path $outSub "slide")
        Write-Host "Rendered PNG pages for $base"
    }
} finally {
    $pp.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($pp) | Out-Null
}
