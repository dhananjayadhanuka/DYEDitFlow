$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $projectRoot 'run.bat'
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $launcher) -or !(Test-Path -LiteralPath $python)) {
    throw 'Run setup.bat in the project folder first.'
}
$desktopPath = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktopPath 'TND Edit.lnk'
if (Test-Path -LiteralPath $shortcutPath) {
    throw "Shortcut already exists; it was preserved: $shortcutPath"
}
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $launcher
$shortcut.WorkingDirectory = $projectRoot
$shortcut.Description = 'Open TND Edit on this computer (local development version)'
$shortcut.Save()
if (!(Test-Path -LiteralPath $shortcutPath)) { throw 'Shortcut creation failed.' }
Write-Output "Created: $shortcutPath"
Write-Output 'Keep the project folder and its .venv in place. This is not a standalone installation.'
