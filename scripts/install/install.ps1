# One-step install of Nabu on Windows.
# Usage (paste into PowerShell):
#   irm https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install/install.ps1 | iex
#
# Checks first and installs Python 3.11+ and Node.js 22.12+ if needed.
# Programs come from winget, which downloads them from the
# official publishers and checks each file's hash.

$ErrorActionPreference = 'Stop'
$Repo = '8intcloud8/ai-accounting'
$Marketplace = 'nabu'

function Update-Path {
    # Pick up programs installed a moment ago without opening a new window.
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machine;$user"
}

function Test-Run([string]$Command, [string[]]$Arguments) {
    # True only when the program exists and succeeds. The Microsoft Store "python"
    # placeholder fails here, so it does not count as Python.
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) { return $false }
    try {
        & $Command @Arguments *> $null
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

function Test-Python {
    $check = 'import sys; sys.exit(sys.version_info < (3, 11))'
    return (Test-Run 'py' @('-3', '-c', $check)) -or (Test-Run 'python' @('-c', $check))
}

function Test-Node {
    $check = 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=12)?0:1)'
    return Test-Run 'node' @('-e', $check)
}

function Install-WithWinget([string]$Name, [string]$Id, [string[]]$Extra = @()) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "$Name is missing and this computer has no winget (App Installer)."
        return $false
    }
    Write-Host "Installing $Name... Windows may ask for permission; click Yes."
    & winget install --exact --id $Id --source winget --silent `
        --accept-package-agreements --accept-source-agreements @Extra | Out-Host
    $installed = $LASTEXITCODE -eq 0
    Update-Path
    return $installed
}

Write-Host ''
if (Test-Python) {
    Write-Host 'Python: already installed.'
} elseif ((Install-WithWinget 'Python' 'Python.Python.3.14' @('--override', '/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1')) -and (Test-Python)) {
    Write-Host 'Python: installed.'
} else {
    Write-Host 'Python could not be installed. Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".'
}

if (-not (Test-Python)) {
    Write-Host 'Install Python, then run this line again.'
    return  # not exit: under 'irm | iex' exit would close the PowerShell window
}

if (Test-Node) {
    Write-Host 'Node.js: already installed.'
} elseif ((Install-WithWinget 'Node.js' 'OpenJS.NodeJS.LTS') -and (Test-Node)) {
    Write-Host 'Node.js: installed.'
} else {
    Write-Host 'Node.js could not be installed. Get the LTS version from https://nodejs.org/ and run this line again.'
    return
}

# Prepare the private Python packages and BAS launcher before the first chat,
# including when the marketplace will be added later through Codex Desktop.
$helperDir = Join-Path ([IO.Path]::GetTempPath()) ("accounting-mcp-" + [Guid]::NewGuid())
try {
    New-Item -ItemType Directory -Path $helperDir | Out-Null
    foreach ($file in @('windows_mcp.py', 'check_environment.py')) {
        Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/$Repo/main/scripts/install/$file" -OutFile (Join-Path $helperDir $file)
    }
    $setup = Join-Path $helperDir 'check_environment.py'
    Write-Host 'Preparing the accounting helper packages and BAS view...'
    if (Test-Run 'py' @('-3', '-c', 'import sys; sys.exit(sys.version_info < (3, 11))')) {
        & py -3 $setup bootstrap | Out-Null
    } else {
        & python $setup bootstrap | Out-Null
    }
    if ($LASTEXITCODE -ne 0) { throw 'Accounting setup failed. See the error above before running the installer again.' }
} finally {
    if (Test-Path $helperDir) { Remove-Item -LiteralPath $helperDir -Recurse -Force }
}

$codex = Get-Command codex -ErrorAction SilentlyContinue
if ($codex) {
    Write-Host 'Adding Nabu to Codex...'
    # A repeat add succeeds without fetching. Refresh only an existing marketplace.
    $marketplaceResult = & codex plugin marketplace add $Repo --json
    if ($LASTEXITCODE -ne 0) { throw 'Codex could not add the Nabu marketplace.' }
    if (($marketplaceResult | ConvertFrom-Json).alreadyAdded) {
        & codex plugin marketplace upgrade $Marketplace | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Codex could not refresh the Nabu marketplace.' }
    }
    & codex plugin add "nabu@$Marketplace" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Codex could not install Nabu.' }
    & codex plugin remove 'ai-accounting@ai-accounting' 2>$null | Out-Null
    Write-Host 'Done. Quit Codex completely and open it again.'
    Write-Host 'Then start a new chat and type: Set up my accounting'
} else {
    Write-Host 'Programs are ready. Quit Codex completely and open it again, then in Codex go to'
    Write-Host 'Plugins > Add marketplace, paste this link and click Install on Nabu:'
    Write-Host "  https://github.com/$Repo.git"
    Write-Host 'Then start a new chat and type: Set up my accounting'
}
