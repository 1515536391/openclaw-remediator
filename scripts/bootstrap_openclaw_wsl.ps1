[CmdletBinding()]
param(
    [string]$Distro = "Ubuntu",
    [string]$LabDir = "~/openclaw-remediator-lab",
    [string]$OpenClawVersion = "latest",
    [string]$NodeMirror = $env:OPENCLAW_NODEJS_MIRROR,
    [string]$NpmRegistry = $env:OPENCLAW_NPM_REGISTRY,
    [switch]$SkipStart
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSVersion.Major -ge 7) {
    $PSNativeCommandUseErrorActionPreference = $false
}

function Invoke-WslBash {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Command,
        [string]$User
    )

    $escapedCommand = $Command.Replace('"', '\"')
    $cli = "wsl -d $Distro"
    if ($User) {
        $cli += " -u $User"
    }
    $cli += " -- bash -lc ""$escapedCommand"""
    $output = & cmd.exe /d /c $cli
    if ($LASTEXITCODE -ne 0) {
        throw "WSL command failed: $Command"
    }
    return $output
}

function Convert-ToBashSingleQuoted {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Value
    )

    $escaped = $Value.Replace("'", "'""'""'")
    return "'$escaped'"
}

function Get-WslEnvFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    $quotedPath = Convert-ToBashSingleQuoted -Value $Path
    $resolvedPath = Invoke-WslBash -Command "LAB_DIR=$quotedPath; eval echo `"`$LAB_DIR/deployment-info.env`""
    $quotedResolvedPath = Convert-ToBashSingleQuoted -Value $resolvedPath
    $lines = Invoke-WslBash -Command "cat $quotedResolvedPath"
    $values = @{}
    foreach ($line in $lines) {
        if (-not $line -or $line.StartsWith("#") -or $line.IndexOf("=") -lt 1) {
            continue
        }
        $parts = $line.Split("=", 2)
        $values[$parts[0]] = $parts[1]
    }
    return $values
}

if (-not (Get-Command wsl -ErrorAction SilentlyContinue)) {
    throw "WSL is not available on this machine."
}

$distros = (& wsl -l -q) | ForEach-Object { ($_ -replace "`0", "").Trim() } | Where-Object { $_ }
if ($distros -notcontains $Distro) {
    throw "WSL distro '$Distro' was not found. Available distros: $($distros -join ', ')"
}

$bashScript = Join-Path $PSScriptRoot "bootstrap_openclaw_wsl.sh"
if (-not (Test-Path $bashScript)) {
    throw "WSL bootstrap script not found: $bashScript"
}

$skipStartValue = if ($SkipStart) { "1" } else { "0" }
$skipSystemPackages = "0"
$quotedWindowsScriptPath = Convert-ToBashSingleQuoted -Value (Resolve-Path $bashScript)
$wslScriptPath = Invoke-WslBash -Command "wslpath -a $quotedWindowsScriptPath"
$wslHome = Invoke-WslBash -Command 'printf "%s" "$HOME"'
$resolvedLabDir = if ($LabDir -eq "~") {
    $wslHome
}
elseif ($LabDir.StartsWith("~/")) {
    "$wslHome/" + $LabDir.Substring(2)
}
else {
    $LabDir
}

& cmd.exe /d /c "wsl -d $Distro -- bash -lc ""sudo -n true"" >nul 2>nul"
if ($LASTEXITCODE -ne 0) {
    Write-Host "sudo requires a password; installing WSL system packages as root first..."
    Invoke-WslBash -User "root" -Command "apt-get update -y && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends curl ca-certificates build-essential git iproute2" | Out-Null
    $skipSystemPackages = "1"
}

Write-Host "Deploying OpenClaw into WSL distro '$Distro'..."
Invoke-WslBash -Command (
    "env " +
    "OPENCLAW_LAB_DIR=" + (Convert-ToBashSingleQuoted -Value $resolvedLabDir) + " " +
    "OPENCLAW_VERSION=" + (Convert-ToBashSingleQuoted -Value $OpenClawVersion) + " " +
    "OPENCLAW_SKIP_START=" + (Convert-ToBashSingleQuoted -Value $skipStartValue) + " " +
    "OPENCLAW_SKIP_SYSTEM_PACKAGES=" + (Convert-ToBashSingleQuoted -Value $skipSystemPackages) + " " +
    ($(if ($NodeMirror) { "OPENCLAW_NODEJS_MIRROR=" + (Convert-ToBashSingleQuoted -Value $NodeMirror) + " " } else { "" })) +
    ($(if ($NpmRegistry) { "OPENCLAW_NPM_REGISTRY=" + (Convert-ToBashSingleQuoted -Value $NpmRegistry) + " " } else { "" })) +
    "bash " + (Convert-ToBashSingleQuoted -Value $wslScriptPath)
) | Write-Host

$deployment = Get-WslEnvFile -Path $resolvedLabDir
$wslLabDir = $deployment["LAB_DIR"]
$wslConfigPath = $deployment["CONFIG_PATH"]
$wslRunScript = $deployment["RUN_SCRIPT"]
$wslStopScript = $deployment["STOP_SCRIPT"]
$wslCheckScript = $deployment["CHECK_SCRIPT"]
$uncTargetPath = "\\wsl$\$Distro\" + ($wslLabDir.TrimStart("/") -replace "/", "\")

Write-Host ""
Write-Host "OpenClaw deployment complete."
Write-Host "OpenClaw version: $($deployment["OPENCLAW_VERSION"])"
Write-Host "Node version: $($deployment["NODE_VERSION"])"
Write-Host "npm version: $($deployment["NPM_VERSION"])"
Write-Host "WSL install dir: $wslLabDir"
Write-Host "WSL config path: $wslConfigPath"
Write-Host "Windows target path: $uncTargetPath"
Write-Host "Start command: wsl -d $Distro -- bash -lc '$wslRunScript'"
Write-Host "Stop command: wsl -d $Distro -- bash -lc '$wslStopScript'"
Write-Host "Check command: wsl -d $Distro -- bash -lc '$wslCheckScript'"
Write-Host ""
Write-Host "Remediator commands:"
Write-Host "openclaw-remediator audit --target `"$uncTargetPath`""
Write-Host "openclaw-remediator plan --target `"$uncTargetPath`""
Write-Host "openclaw-remediator fix --target `"$uncTargetPath`" --dry-run"
Write-Host "openclaw-remediator verify --target `"$uncTargetPath`""
Write-Host ""
Write-Host "If UNC paths are inconvenient in your shell, run from WSL instead:"
Write-Host "wsl -d $Distro -- bash -lc 'cd $wslLabDir && $wslCheckScript'"
