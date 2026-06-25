$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$desktopPath = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktopPath 'HideTBH.lnk'
$distExePath = Join-Path $projectRoot 'dist\HideTBH.exe'
$fallbackLauncherPath = Join-Path $projectRoot 'launch_hide_tbh.vbs'
$iconPath = Join-Path $projectRoot 'assets\HideTBH.ico'

if (Test-Path $distExePath) {
	$targetPath = $distExePath
}
else {
	$targetPath = $fallbackLauncherPath
}

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $targetPath
$shortcut.WorkingDirectory = $projectRoot
if (Test-Path $iconPath) {
	$shortcut.IconLocation = "$iconPath,0"
}
else {
	$shortcut.IconLocation = "$env:SystemRoot\System32\shell32.dll,44"
}
$shortcut.Save()

Write-Host "Atalho criado em: $shortcutPath"
