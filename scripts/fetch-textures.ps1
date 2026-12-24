# Fetch CC0 2K studio HDRI & PBR metal/wood maps from Poly Haven into assets/textures/
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$texDir = Join-Path $repoRoot 'assets\textures'
New-Item -ItemType Directory -Force -Path $texDir | Out-Null

function Get-AssetFile($url, $dest) {
    if (Test-Path -LiteralPath $dest) {
        Write-Host "Skip existing: $(Split-Path -Leaf $dest)"
        return
    }
    Write-Host "Downloading $(Split-Path -Leaf $dest)..."
    Invoke-WebRequest -Uri $url -OutFile $dest
}

$hFiles = Invoke-RestMethod 'https://api.polyhaven.com/files/studio_small_09'
Get-AssetFile $hFiles.hdri.'2k'.hdr.url (Join-Path $texDir 'studio.hdr')

$mFiles = Invoke-RestMethod 'https://api.polyhaven.com/files/metal_plate'
Get-AssetFile $mFiles.Diffuse.'2k'.png.url      (Join-Path $texDir 'metal_diff.png')
Get-AssetFile $mFiles.Rough.'2k'.png.url        (Join-Path $texDir 'metal_rough.png')
Get-AssetFile $mFiles.Displacement.'2k'.png.url (Join-Path $texDir 'metal_bump.png')

$wFiles = Invoke-RestMethod 'https://api.polyhaven.com/files/black_walnut_veneer_01'
Get-AssetFile $wFiles.Diffuse.'2k'.png.url      (Join-Path $texDir 'walnut_diff.png')
Get-AssetFile $wFiles.Rough.'2k'.png.url        (Join-Path $texDir 'walnut_rough.png')
Get-AssetFile $wFiles.Displacement.'2k'.png.url (Join-Path $texDir 'walnut_bump.png')

Write-Host "Done. Textures ready in $texDir"
