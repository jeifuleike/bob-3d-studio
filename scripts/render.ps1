param(
    [Parameter(Mandatory = $true)]
    [string]$Scene,

    [ValidateSet('check', 'preview', 'hd', 'glb', 'gif')]
    [string]$Mode = 'preview',

    [int]$Cam = 0,
    [string]$Size = '',
    [int]$Spp = 0,
    [int]$Frames = 36,
    [int]$Fps = 15,
    [string]$Out = ''
)

$ErrorActionPreference = 'Stop'

function Resolve-BobBinary {
    if ($env:BOB_BIN -and (Test-Path -LiteralPath $env:BOB_BIN)) { return $env:BOB_BIN }
    $cmd = Get-Command bob -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fallback = Join-Path $env:USERPROFILE 'Downloads\bob-gpu-windows-x86_64.exe'
    if (Test-Path -LiteralPath $fallback) { return $fallback }
    throw "bob executable not found. Set `$env:BOB_BIN or add bob.exe to PATH."
}

$bob = Resolve-BobBinary
$repoRoot = Split-Path -Parent $PSScriptRoot
$sceneFile = if (Test-Path -LiteralPath $Scene -PathType Leaf) {
    (Resolve-Path -LiteralPath $Scene).Path
} else {
    $candidate = Join-Path $repoRoot "scenes\$Scene\scene.pipe"
    if (-not (Test-Path -LiteralPath $candidate)) { throw "Scene not found: $Scene" }
    (Resolve-Path -LiteralPath $candidate).Path
}

$sceneDir = Split-Path -Parent $sceneFile
$outDir = Join-Path $sceneDir 'out'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

Push-Location $sceneDir
try {
    switch ($Mode) {
        'check' {
            & $bob eval $sceneFile
        }
        'preview' {
            $sz = if ($Size) { $Size } else { '760x600' }
            $sp = if ($Spp -gt 0) { $Spp } else { 24 }
            $target = if ($Out) { $Out } else { Join-Path $outDir "preview_cam$Cam.png" }
            & $bob render --set "cam_mode=$Cam" --size $sz --spp $sp --out $target $sceneFile
        }
        'hd' {
            $sz = if ($Size) { $Size } else { '1120x880' }
            $sp = if ($Spp -gt 0) { $Spp } else { 64 }
            $target = if ($Out) { $Out } else { Join-Path $outDir "hd_cam$Cam.png" }
            & $bob render --set "cam_mode=$Cam" --size $sz --spp $sp --out $target $sceneFile
        }
        'glb' {
            $target = if ($Out) { $Out } else { Join-Path $outDir 'model.glb' }
            & $bob eval --scene --out $target $sceneFile
        }
        'gif' {
            $sz = if ($Size) { $Size } else { '540x432' }
            $sp = if ($Spp -gt 0) { $Spp } else { 14 }
            $target = if ($Out) { $Out } else { Join-Path $outDir 'turntable.gif' }
            & $bob render --set "cam_mode=$Cam" --size $sz --spp $sp --frames $Frames --fps $Fps --out $target $sceneFile
        }
    }
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}
