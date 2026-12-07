# Local Nuitka onefile + Inno Setup build script for Windows
param(
    [string]$Version = "1.0.0",
    [string]$PythonExe = "python"
)

$ErrorActionPreference = "Stop"

$Arch = if ($env:PROCESSOR_ARCHITECTURE -eq "ARM64") { "arm64" } else { "x64" }
$OutDir = "dist"
$PortableName = "ProjectileMotionStudio-windows-$Arch-portable.exe"
$PortablePath = Join-Path $OutDir $PortableName

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Write-Host "Building Nuitka onefile binary for Windows ($Arch)..." -ForegroundColor Cyan

& $PythonExe -m nuitka `
    --onefile `
    --assume-yes-for-downloads `
    --enable-plugin=pyside6 `
    --include-qt-plugins=sensible,styles `
    --include-module=PySide6.QtOpenGL `
    --include-module=PySide6.QtOpenGLWidgets `
    --windows-console-mode=disable `
    --windows-icon-from-ico=assets/icon.ico `
    --windows-company-name="alim0820" `
    --windows-product-name="Projectile Motion Studio" `
    --windows-file-version="$Version.0" `
    --windows-product-version="$Version.0" `
    --include-data-dir=assets=assets `
    --nofollow-import-to=PyQt5,PyQt6,PySide2,tkinter,matplotlib,scipy,pandas `
    --output-dir="$OutDir" `
    --output-filename="$PortableName" `
    main.py

if ($LASTEXITCODE -ne 0) {
    throw "Nuitka build failed with exit code $LASTEXITCODE"
}

Write-Host "Portable executable built: $PortablePath" -ForegroundColor Green

Write-Host "Running packaged executable self-check..." -ForegroundColor Cyan
$env:QT_QPA_PLATFORM = "offscreen"
& $PortablePath --version
if ($LASTEXITCODE -ne 0) {
    throw "Packaged executable --version check failed with exit code $LASTEXITCODE"
}
& $PortablePath --self-check
if ($LASTEXITCODE -ne 0) {
    throw "Packaged executable --self-check failed with exit code $LASTEXITCODE"
}
Write-Host "Self-check passed!" -ForegroundColor Green

$Iscc = Get-Command iscc -ErrorAction SilentlyContinue
if (-not $Iscc) {
    $DefaultIscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    if (Test-Path $DefaultIscc) {
        $Iscc = $DefaultIscc
    }
}

if ($Iscc) {
    Write-Host "Building Windows installer with Inno Setup..." -ForegroundColor Cyan
    & $Iscc "/DMyAppVersion=$Version" "/DMyAppArch=$Arch" "/DMyBinaryPath=..\..\$PortablePath" "installer\windows\setup.iss"
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup failed with exit code $LASTEXITCODE"
    }
    Write-Host "Installer built in $OutDir/" -ForegroundColor Green
} else {
    Write-Host "Inno Setup (ISCC.exe) not found; skipped .exe installer creation." -ForegroundColor Yellow
}
