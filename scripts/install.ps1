# One-step install of AI Accounting on Windows.
# Usage (paste into PowerShell):
#   irm https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.ps1 | iex
#
# Checks first and installs only what is missing or too old: Python 3.11+, Git, and
# (on a yes) Node.js 22.12+. Programs come from winget, which downloads them from the
# official publishers and checks each file's hash.

$ErrorActionPreference = 'Stop'
$Repo = '8intcloud8/ai-accounting'
$Marketplace = 'ai-accounting'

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

function Test-Git { return Test-Run 'git' @('--version') }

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

if (Test-Git) {
    Write-Host 'Git: already installed.'
} elseif ((Install-WithWinget 'Git' 'Git.Git') -and (Test-Git)) {
    Write-Host 'Git: installed.'
} else {
    Write-Host 'Git could not be installed. Get it from https://git-scm.com/download/win (keep clicking Next).'
}

if (Test-Node) {
    Write-Host 'Node.js: already installed.'
} else {
    $answer = Read-Host 'Node.js is only needed to use Xero. Install it now? [Y/n]'
    if ($answer -match '^[Nn]') {
        Write-Host 'Node.js: skipped (only needed for Xero; run this again to add it later).'
    } elseif ((Install-WithWinget 'Node.js' 'OpenJS.NodeJS.LTS') -and (Test-Node)) {
        Write-Host 'Node.js: installed.'
    } else {
        Write-Host 'Node.js could not be installed. Get the LTS version from https://nodejs.org/ instead.'
    }
}

Write-Host ''
if (-not ((Test-Python) -and (Test-Git))) {
    Write-Host 'Install the missing programs above, then run this line again.'
    return  # not exit: under 'irm | iex' exit would close the PowerShell window
}

# Prepare the private Python packages and BAS launcher before the first chat,
# including when the marketplace will be added later through Codex Desktop.
$helperDir = Join-Path ([IO.Path]::GetTempPath()) ("accounting-mcp-" + [Guid]::NewGuid())
try {
    New-Item -ItemType Directory -Path $helperDir | Out-Null
    foreach ($file in @('windows_mcp.py', 'check_environment.py')) {
        Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/$Repo/main/scripts/$file" -OutFile (Join-Path $helperDir $file)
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
    Write-Host 'Adding AI Accounting to Codex...'
    # A repeat add succeeds without fetching. Refresh only an existing marketplace.
    $marketplaceResult = & codex plugin marketplace add $Repo --json
    if ($LASTEXITCODE -ne 0) { throw 'Codex could not add the AI Accounting marketplace.' }
    if (($marketplaceResult | ConvertFrom-Json).alreadyAdded) {
        & codex plugin marketplace upgrade $Marketplace | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Codex could not refresh the AI Accounting marketplace.' }
    }
    & codex plugin add "ai-accounting@$Marketplace" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Codex could not install AI Accounting.' }
    Write-Host 'Done. Quit Codex completely and open it again.'
    Write-Host 'Then start a new chat and type: Set up my accounting'
} else {
    Write-Host 'Programs are ready. Quit Codex completely and open it again, then in Codex go to'
    Write-Host 'Plugins > Add marketplace, paste this link and click Install on AI Accounting:'
    Write-Host "  https://github.com/$Repo.git"
    Write-Host 'Then start a new chat and type: Set up my accounting'
}
