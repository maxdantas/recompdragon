# Build standalone Windows executables (GUI + lightweight CLI)
# Usage: .\packaging\windows\build-exe.ps1
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
Push-Location $Root
try {
    python -m pip install --upgrade pyinstaller PySide6

    # 1. Cobra Studio GUI (.exe, windowed, bundles mouse image + icon)
    python -m PyInstaller --noconfirm --clean --onefile --windowed `
        --name CobraStudio-windows-x64 `
        --icon packaging\cobra_studio.ico `
        --add-data "cobra_m711\assets\cobra_m711.png;cobra_m711\assets" `
        --exclude-module PySide6.QtWebEngineCore `
        --exclude-module PySide6.QtWebEngineWidgets `
        --exclude-module PySide6.QtWebEngineQuick `
        --exclude-module PySide6.QtQuick `
        --exclude-module PySide6.QtQml `
        --exclude-module PySide6.Qt3DCore `
        --exclude-module PySide6.Qt3DRender `
        --exclude-module PySide6.QtMultimedia `
        --exclude-module PySide6.QtPdf `
        --exclude-module PySide6.QtSql `
        --exclude-module PySide6.QtNetwork `
        --exclude-module PySide6.QtCharts `
        --exclude-module PySide6.QtGraphs `
        --exclude-module tkinter `
        cobra_m711\launcher.py

    # 2. Lightweight CLI-only binary (no Qt bundled)
    python -m PyInstaller --noconfirm --clean --onefile --console `
        --name cobra-m711-cli-windows-x64 `
        --icon packaging\cobra_studio.ico `
        --exclude-module PySide6 `
        --exclude-module tkinter `
        cobra_m711\__main__.py

    Write-Host ""
    Write-Host "Built executables in dist\:"
    Get-ChildItem dist\*.exe | Select-Object Name, Length
} finally {
    Pop-Location
}
