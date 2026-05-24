# Creates a desktop shortcut that launches the Wedding Photo Selector app.
# Run this once: right-click -> "Run with PowerShell", or double-click create_desktop_shortcut.bat.

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$target = Join-Path $projectRoot "start.bat"
$iconCandidate = Join-Path $projectRoot "frontend\public\favicon.ico"

if (-not (Test-Path $target)) {
    Write-Host "ERROR: start.bat not found at $target" -ForegroundColor Red
    exit 1
}

$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "Wedding Photo Selector.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $target
$shortcut.WorkingDirectory = $projectRoot
$shortcut.WindowStyle = 1
$shortcut.Description = "Launch Wedding Photo Selector (backend + frontend)"
if (Test-Path $iconCandidate) {
    $shortcut.IconLocation = $iconCandidate
}
$shortcut.Save()

Write-Host ""
Write-Host "Desktop shortcut created:" -ForegroundColor Green
Write-Host "  $shortcutPath"
Write-Host ""
Write-Host "Double-click 'Wedding Photo Selector' on your desktop to launch the app." -ForegroundColor Cyan
