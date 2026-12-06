# Build standalone Windows executables (GUI + lightweight CLI)
# Usage: .\packaging\windows\build-exe.ps1
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
Push-Location $Root
try {
    python -m pip install --upgrade pyinstaller PySide6

    # 1. Recompdragon GUI (.exe, windowed, bundles mouse image + logo + multi-res icon)
    python -m PyInstaller --noconfirm --clean --onefile --windowed `
        --name Recompdragon-windows-x64 `
        --icon packaging\recompdragon.ico `
        --add-data "cobra_m711\assets\cobra_m711.png;cobra_m711\assets" `
        --add-data "cobra_m711\assets\logo.png;cobra_m711\assets" `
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
        --exclude-module PySide6.QtBluetooth `
        --exclude-module PySide6.QtDesigner `
        --exclude-module PySide6.QtHelp `
        --exclude-module PySide6.QtLocation `
        --exclude-module PySide6.QtNfc `
        --exclude-module PySide6.QtPositioning `
        --exclude-module PySide6.QtPrintSupport `
        --exclude-module PySide6.QtQuick3D `
        --exclude-module PySide6.QtRemoteObjects `
        --exclude-module PySide6.QtScxml `
        --exclude-module PySide6.QtSensors `
        --exclude-module PySide6.QtSerialPort `
        --exclude-module PySide6.QtSpatialAudio `
        --exclude-module PySide6.QtStateMachine `
        --exclude-module PySide6.QtSvg `
        --exclude-module PySide6.QtTest `
        --exclude-module PySide6.QtTextToSpeech `
        --exclude-module PySide6.QtWebChannel `
        --exclude-module PySide6.QtWebSockets `
        --exclude-module PySide6.QtXml `
        --exclude-module tkinter `
        cobra_m711\launcher.py

    # 2. Lightweight CLI-only binary (no Qt bundled)
    python -m PyInstaller --noconfirm --clean --onefile --console `
        --name recompdragon-cli-windows-x64 `
        --icon packaging\recompdragon.ico `
        --exclude-module PySide6 `
        --exclude-module tkinter `
        cobra_m711\__main__.py

    Write-Host ""
    Write-Host "Built executables in dist\:"
    Get-ChildItem dist\*.exe | Select-Object Name, Length
} finally {
    Pop-Location
}
