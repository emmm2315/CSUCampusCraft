[CmdletBinding()]
param([switch]$Stop)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$localDir = Join-Path $PSScriptRoot '.local'
New-Item -ItemType Directory -Force -Path $localDir | Out-Null
$secret = Join-Path $localDir 'craft-pg-password'
$processes = Join-Path $localDir 'craft-processes.json'
if (!(Test-Path -LiteralPath $secret)) {
    if ($Stop) { throw 'Missing local demo configuration.' }
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    [IO.File]::WriteAllText($secret, [BitConverter]::ToString($bytes).Replace('-', ''))
}
$env:CRAFT_DB_PASSWORD = [IO.File]::ReadAllText($secret)
function Assert-ExitCode {
    if ($LASTEXITCODE -ne 0) { throw "Command exited with $LASTEXITCODE" }
}
function Test-OwnedProcess($entry) {
    $p = Get-Process -Id $entry.id -ErrorAction SilentlyContinue
    if ($null -eq $p -or $p.StartTime.ToUniversalTime().Ticks.ToString() -ne $entry.started) { return $false }
    $expected = $entry.path
    if (!$expected) { $expected = (Resolve-Path 'backend/campuscraft.exe').Path }
    return ($p.Path -eq $expected)
}
if (Test-Path -LiteralPath $processes) {
    $tracked = Get-Content -Raw -LiteralPath $processes | ConvertFrom-Json
    foreach ($entry in $tracked) {
        if (Test-OwnedProcess $entry) {
            if (!$Stop) { throw 'Already running. Use -Stop first.' }
            $owned = Get-Process -Id $entry.id
            Stop-Process -InputObject $owned
            if (!$owned.WaitForExit(5000)) { throw 'Timed out stopping demo process.' }
        }
    }
    Remove-Item -LiteralPath $processes
}
if ($Stop) {
    docker compose stop postgres
    Assert-ExitCode
    return
}
foreach ($port in 8090,4189) {
    if ([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners().Port -contains $port) { throw "Port $port is occupied." }
}
go -C backend build -o campuscraft.exe .
Assert-ExitCode
npm.cmd --prefix web ci --no-audit --no-fund --prefer-offline
Assert-ExitCode
npm.cmd --prefix web run build
Assert-ExitCode
docker compose up -d --wait postgres
Assert-ExitCode
$env:DATABASE_URL = "postgres://craft:$($env:CRAFT_DB_PASSWORD)@127.0.0.1:55438/craft?sslmode=disable"
$env:LISTEN_ADDR = '127.0.0.1:8090'
$env:COOKIE_SECURE = '0'
$apiPath = (Resolve-Path 'backend/campuscraft.exe').Path
$nodePath = (Get-Command node.exe).Source
$children = @()
try {
    $children += Start-Process -FilePath $apiPath -WindowStyle Hidden -PassThru -RedirectStandardError (Join-Path $localDir 'api.log')
    Remove-Item Env:DATABASE_URL,Env:CRAFT_DB_PASSWORD
    $children += Start-Process -FilePath $nodePath -ArgumentList 'node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 4189 --strictPort' -WorkingDirectory (Resolve-Path 'web') -WindowStyle Hidden -PassThru -RedirectStandardError (Join-Path $localDir 'web.log')
    $entries = for ($i = 0; $i -lt $children.Count; $i++) {
        $child = $children[$i]
        @{id=$child.Id; path=@($apiPath, $nodePath)[$i]; started=$child.StartTime.ToUniversalTime().Ticks.ToString()}
    }
    $entries | ConvertTo-Json | Set-Content -LiteralPath $processes
    for ($attempt=0; $attempt -lt 30; $attempt++) {
        if ($children.HasExited -contains $true) { throw 'Startup failed. Check .local logs.' }
        try {
            $themes = Invoke-RestMethod -Uri 'http://127.0.0.1:4189/api/v1/categories' -TimeoutSec 2
            Write-Output "Ready http://127.0.0.1:4189/ and http://127.0.0.1:4189/admin ($($themes.Count) categories)"
            return
        } catch { Start-Sleep -Milliseconds 400 }
    }
    throw 'API did not become ready.'
} catch {
    foreach ($child in $children) { if (!$child.HasExited) { $child.Kill() } }
    throw
}
