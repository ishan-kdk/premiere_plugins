param([switch]$Speech)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$Root = (Get-Location).Path
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Install Python 3.11/3.12 with the Windows py launcher." }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue) -or -not (Get-Command ffprobe -ErrorAction SilentlyContinue)) { throw "Install FFmpeg and add its bin folder to PATH; reopen PowerShell." }
if (-not (Test-Path backend\.venv\Scripts\python.exe)) {
    py -3.11 -m venv backend\.venv
    if ($LASTEXITCODE -ne 0) { py -3.12 -m venv backend\.venv }
    if ($LASTEXITCODE -ne 0) { throw "Python virtual environment creation failed." }
}
$Python = Join-Path $Root "backend\.venv\Scripts\python.exe"
& $Python -m pip install -r backend\requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
if ($Speech) {
    & $Python -m pip install -r backend\requirements-speech.txt
    if ($LASTEXITCODE -ne 0) { throw "Optional speech installation failed." }
}
New-Item -ItemType Directory -Force media,work | Out-Null
if (-not (Test-Path backend\.env)) {
    $Token = & $Python -c "import secrets; print(secrets.token_urlsafe(32))"
    $Media = (Join-Path $Root "media").Replace('\','/')
    $Work = (Join-Path $Root "work").Replace('\','/')
    # Quoted dotenv values keep Windows paths and spaces intact.
    @"
EDITOR_AI_TOKEN=$Token
EDITOR_AI_MEDIA_ROOTS="$Media"
EDITOR_AI_WORKSPACE="$Work"
CLOUD_ENABLED=true
CLOUD_API_KEY=freellmapi-f917d40406fbf92d07df69cf3f145db223b210700b72ab50
CLOUD_BASE_URL=http://127.0.0.1:31415/v1
CLOUD_MODEL=auto
WHISPER_MODEL=small
"@ | Set-Content -Encoding ascii backend\.env
    # Write token to plugin config for auto-connect
    $Config = Join-Path $Root "premiere-plugin\token.json"
    @{ token = $Token } | ConvertTo-Json -Compress | Set-Content -Encoding ascii $Config
    Write-Host "Backend token (paste into the Premiere panel): $Token"
} else {
    # Read existing token and update plugin config
    if (Test-Path backend\.env) {
        $EnvContent = Get-Content backend\.env -Raw
        if ($EnvContent -match "EDITOR_AI_TOKEN=(.+?)(?:\r?\n|$)") {
            $Token = $matches[1]
            $Config = Join-Path $Root "premiere-plugin\token.json"
            @{ token = $Token } | ConvertTo-Json -Compress | Set-Content -Encoding ascii $Config
        }
    }
    Write-Host "Existing backend/.env preserved. Read EDITOR_AI_TOKEN there."
}
Write-Host "Setup complete. Copy test videos to $Root\media. Run scripts\start.ps1."
