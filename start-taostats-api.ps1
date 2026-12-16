param()

$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Create the project virtual environment first. See README.md.'
}
$previousKey = $env:TAOSTATS_API_KEY
$secureKey = Read-Host 'Enter your Taostats API key (hidden)' -AsSecureString
try {
    $env:TAOSTATS_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password
    if ([string]::IsNullOrWhiteSpace($env:TAOSTATS_API_KEY)) {
        throw 'An API key is required.'
    }
    Push-Location $PSScriptRoot
    try {
        & $python -m uvicorn api:app --host 127.0.0.1 --port 8010
    } finally {
        Pop-Location
    }
} finally {
    $env:TAOSTATS_API_KEY = $previousKey
    $secureKey.Dispose()
}
