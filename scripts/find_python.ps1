# Print the absolute path of a working Python 3.11+ interpreter for Codex.
param([string]$CodexHome = $env:CODEX_HOME)

if (-not $CodexHome) { $CodexHome = Join-Path $HOME '.codex' }
# Keeping the version check and path output in one call also rejects Store aliases.
$probe = 'import sys; print(sys.executable) if sys.version_info >= (3, 11) else sys.exit(1)'

function Resolve-Python([string]$Executable, [string[]]$Prefix = @()) {
    try {
        $result = & $Executable @Prefix -c $probe 2>$null
        if ($LASTEXITCODE -eq 0 -and $result -and (Test-Path -LiteralPath $result -PathType Leaf)) {
            return $result
        }
    } catch { }
}

$saved = Join-Path $CodexHome 'accounting-mcp/python-path.txt'
if (Test-Path -LiteralPath $saved -PathType Leaf) {
    $path = Resolve-Python ((Get-Content -LiteralPath $saved -Raw -Encoding UTF8).Trim())
    if ($path) { $path; return }
}

foreach ($name in @('py', 'python', 'python3')) {
    $exe = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($exe) {
        $prefix = if ($name -eq 'py') { @('-3') } else { @() }
        $path = Resolve-Python $exe.Source $prefix
        if ($path) { $path; return }
    }
}

if ($env:OS -eq 'Windows_NT') {
    $registered = Get-Item -Path @(
        'HKCU:\Software\Python\*\*\InstallPath',
        'HKLM:\Software\Python\*\*\InstallPath',
        'HKLM:\Software\WOW6432Node\Python\*\*\InstallPath'
    ) -ErrorAction SilentlyContinue
    foreach ($entry in $registered) {
        $exe = $entry.GetValue('ExecutablePath')
        if (-not $exe -and $entry.GetValue('')) { $exe = Join-Path ($entry.GetValue('')) 'python.exe' }
        if ($exe) {
            $path = Resolve-Python $exe
            if ($path) { $path; return }
        }
    }
}

# Install folders, newest first: the classic installer (Programs\Python\Python3xx, or
# Program Files for all users) and the Python install manager (Python\pythoncore-3.xx-64),
# whose py/python commands are app aliases Codex often cannot run.
$folders = @()
if ($env:LOCALAPPDATA) {
    $folders += Join-Path $env:LOCALAPPDATA 'Python/pythoncore-3*/python.exe'
    $folders += Join-Path $env:LOCALAPPDATA 'Programs/Python/Python3*/python.exe'
}
foreach ($root in @($env:ProgramFiles, ${env:ProgramFiles(x86)})) {
    if ($root) { $folders += Join-Path $root 'Python3*/python.exe' }
}
function Minor-Version($exe) {
    $match = [regex]::Match($exe.Directory.Name, '3[.]?(\d+)')
    if ($match.Success) { [int]$match.Groups[1].Value } else { 0 }
}
$installed = Get-Item -Path $folders -ErrorAction SilentlyContinue | Sort-Object -Descending { Minor-Version $_ }
foreach ($exe in $installed) {
    $path = Resolve-Python $exe.FullName
    if ($path) { $path; return }
}

throw 'Codex could not locate a runnable Python 3.11 or newer.'
