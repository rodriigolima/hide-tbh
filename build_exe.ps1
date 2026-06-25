param(
	[string]$PythonCmd = 'python',
	[switch]$SkipInstall
)

$ErrorActionPreference = 'Stop'

if (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue) {
	$PSNativeCommandUseErrorActionPreference = $false
}

function Test-PyInstaller {
	param([string]$PythonCommand)

	& $PythonCommand -c "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('PyInstaller') else 1)" *> $null
	return ($LASTEXITCODE -eq 0)
}

function Test-PythonModule {
	param(
		[string]$PythonCommand,
		[string]$ModuleName
	)

	& $PythonCommand -c "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('$ModuleName') else 1)" *> $null
	return ($LASTEXITCODE -eq 0)
}

function Invoke-Checked {
	param(
		[string]$Executable,
		[string[]]$Arguments,
		[string]$ErrorMessage
	)

	& $Executable @Arguments
	if ($LASTEXITCODE -ne 0) {
		throw $ErrorMessage
	}
}

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

# Prevent file lock on dist\HideTBH.exe during PyInstaller rebuild.
$runningInstances = Get-Process -Name 'HideTBH' -ErrorAction SilentlyContinue
if ($runningInstances) {
	Write-Warning 'Instancias do HideTBH detectadas em execucao. Encerrando antes do build...'
	$runningInstances | Stop-Process -Force -ErrorAction SilentlyContinue
	Start-Sleep -Milliseconds 300
}

$iconPath = Join-Path $projectRoot 'assets\HideTBH.ico'
$srcPath = Join-Path $projectRoot 'src'
$pyInstallerArgs = @(
	'-m',
	'PyInstaller',
	'--noconfirm',
	'--clean',
	'--onefile',
	'--noconsole',
	'--paths',
	$srcPath,
	'--hidden-import',
	'hide_tbh.app',
	'--name',
	'HideTBH'
)

if (Test-Path $iconPath) {
	$pyInstallerArgs += @('--icon', $iconPath)
	$pyInstallerArgs += @('--add-data', "$iconPath;assets")
}

$pyInstallerArgs += 'hide-tbh.py'

if (-not (Test-PyInstaller -PythonCommand $PythonCmd)) {
	if ($SkipInstall) {
		throw 'PyInstaller nao encontrado e -SkipInstall foi usado. Instale o PyInstaller e rode novamente.'
	}

	Write-Host 'PyInstaller nao encontrado. Tentando instalar via pip...'
	try {
		Invoke-Checked -Executable $PythonCmd -Arguments @('-m', 'pip', 'install', '--disable-pip-version-check', 'pyinstaller') -ErrorMessage 'Falha ao instalar PyInstaller via pip.'
	}
	catch {
		Write-Host 'Falha ao instalar PyInstaller via pip.'
		Write-Host 'Se voce estiver em rede corporativa, configure proxy/indice interno do pip e tente novamente.'
		throw
	}
}

if (-not (Test-PyInstaller -PythonCommand $PythonCmd)) {
	throw 'PyInstaller continua indisponivel. Verifique acesso de rede, proxy e repositorio do pip.'
}

$requiredModules = @('keyboard', 'pystray', 'PIL')
$missingModules = @()

foreach ($module in $requiredModules) {
	if (-not (Test-PythonModule -PythonCommand $PythonCmd -ModuleName $module)) {
		$missingModules += $module
	}
}

if ($missingModules.Count -gt 0) {
	if ($SkipInstall) {
		throw "Dependencias ausentes para build: $($missingModules -join ', '). Instale com: $PythonCmd -m pip install -r requirements.txt"
	}

	Write-Host "Dependencias ausentes detectadas: $($missingModules -join ', '). Instalando requirements.txt..."
	Invoke-Checked -Executable $PythonCmd -Arguments @('-m', 'pip', 'install', '--disable-pip-version-check', '-r', (Join-Path $projectRoot 'requirements.txt')) -ErrorMessage 'Falha ao instalar dependencias de runtime (requirements.txt).'
}

Invoke-Checked -Executable $PythonCmd -Arguments $pyInstallerArgs -ErrorMessage 'Falha no build do PyInstaller.'

$distExe = Join-Path $projectRoot 'dist\HideTBH.exe'
$rootExe = Join-Path $projectRoot 'HideTBH.exe'

if (-not (Test-Path $distExe)) {
	throw "Build finalizado sem gerar o arquivo esperado em: $distExe"
}

try {
	Copy-Item -Path $distExe -Destination $rootExe -Force
	Write-Host "Build concluido: $rootExe"
}
catch [System.IO.IOException] {
	$timestampedExe = Join-Path $projectRoot ("HideTBH-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + ".exe")
	Write-Warning "Nao foi possivel sobrescrever $rootExe porque o arquivo esta em uso por outro processo."
	Write-Warning "Feche o app em execucao para liberar o arquivo."

	try {
		Copy-Item -Path $distExe -Destination $timestampedExe -Force
		Write-Host "Build concluido em: $distExe"
		Write-Host "Copia alternativa criada em: $timestampedExe"
	}
	catch {
		Write-Host "Build concluido em: $distExe"
		Write-Warning "Nao foi possivel criar copia alternativa na raiz do projeto."
	}
}