<#
.SYNOPSIS
    CSUCampusCraft 双端一键联调启动 / 停止辅助脚本（实验一演示专用）
.DESCRIPTION
    自动检查 JDK 与构建产物（缺失或指定 -Build 时自动打包），以安全交互方式读取
    MySQL 应用口令（或复用当前终端已设置的 CSUCAMPUSCRAFT_DB_* 环境变量），
    分别拉起用户端 (8080) 与管理端 (8081)，支持就绪探测、自动打开浏览器及一键停止。
    严格遵守 spring.sql.init.mode=never，绝不自动清库或改写数据库。
.EXAMPLE
    .\start-demo.ps1 -OpenBrowser
    .\start-demo.ps1 -Build -OpenBrowser
    .\start-demo.ps1 -Stop
#>
[CmdletBinding()]
param(
    [switch]$Build,
    [switch]$OpenBrowser,
    [switch]$Stop,
    [int]$UserPort = 8080,
    [int]$AdminPort = 8081
)

$ErrorActionPreference = 'Stop'
$RepoRoot = $PSScriptRoot
$LocalStateDir = Join-Path $RepoRoot '.local'
$PidFile = Join-Path $LocalStateDir 'demo-pids.json'

function Stop-DemoProcesses {
    if (Test-Path -LiteralPath $PidFile) {
        try {
            $saved = Get-Content -LiteralPath $PidFile -Raw | ConvertFrom-Json
            foreach ($procId in @($saved.userPid, $saved.adminPid)) {
                if ($procId) {
                    $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
                    if ($proc -and $proc.ProcessName -like 'java*') {
                        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
                        Write-Host "[已停止] Java 进程 PID=$procId" -ForegroundColor Yellow
                    }
                }
            }
        } finally {
            Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
        }
    } else {
        Write-Host "未找到由本脚本记录的运行中进程文件 (.demo-pids.json)。" -ForegroundColor DarkGray
    }
}

if ($Stop) {
    Stop-DemoProcesses
    return
}

if (-not (Get-Command java -ErrorAction SilentlyContinue)) {
    throw '未在 PATH 中找到 java，请先设置 JAVA_HOME（推荐 JDK 21）后再运行。'
}

$UserJar = Join-Path $RepoRoot 'csucampuscraft-user\target\csucampuscraft-user-0.0.1-SNAPSHOT.jar'
$AdminJar = Join-Path $RepoRoot 'csucampuscraft-admin\target\csucampuscraft-admin-0.0.1-SNAPSHOT.jar'
$Mvnw = Join-Path $RepoRoot 'mvnw.cmd'

if ($Build -or -not (Test-Path -LiteralPath $UserJar) -or -not (Test-Path -LiteralPath $AdminJar)) {
    Write-Host '[1/3] 正在打包双端可执行 JAR（跳过测试以加速启动）...' -ForegroundColor Cyan
    & $Mvnw -f (Join-Path $RepoRoot 'csucampuscraft-user\pom.xml') -DskipTests package
    if ($LASTEXITCODE -ne 0) { throw '用户端打包失败。' }
    & $Mvnw -f (Join-Path $RepoRoot 'csucampuscraft-admin\pom.xml') -DskipTests package
    if ($LASTEXITCODE -ne 0) { throw '管理端打包失败。' }
}

foreach ($port in @($UserPort, $AdminPort)) {
    $inUse = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($inUse) {
        throw "端口 $port 已被占用（PID=$($inUse[0].OwningProcess)）。若为上次启动残留，可执行 .\start-demo.ps1 -Stop 或更换端口。"
    }
}

if (-not $env:CSUCAMPUSCRAFT_DB_URL) {
    $env:CSUCAMPUSCRAFT_DB_URL = 'jdbc:mysql://127.0.0.1:3306/csucampuscraft'
}
if (-not $env:CSUCAMPUSCRAFT_DB_USER) {
    $env:CSUCAMPUSCRAFT_DB_USER = 'csucampuscraft'
}
if ($null -eq $env:CSUCAMPUSCRAFT_DB_PASSWORD) {
    $secure = Read-Host "请输入本机 MySQL 账号 [$($env:CSUCAMPUSCRAFT_DB_USER)] 的口令（留空直接回车）" -AsSecureString
    $env:CSUCAMPUSCRAFT_DB_PASSWORD = [System.Net.NetworkCredential]::new('', $secure).Password
}

Write-Host "[2/3] 正在后台启动双端服务（DB=$($env:CSUCAMPUSCRAFT_DB_URL)）..." -ForegroundColor Cyan
$userProc = Start-Process -FilePath 'java' -ArgumentList @('-jar', $UserJar, "--server.port=$UserPort") -WorkingDirectory $RepoRoot -WindowStyle Minimized -PassThru
$adminProc = Start-Process -FilePath 'java' -ArgumentList @('-jar', $AdminJar, "--server.port=$AdminPort") -WorkingDirectory $RepoRoot -WindowStyle Minimized -PassThru

if (-not (Test-Path -LiteralPath $LocalStateDir)) {
    New-Item -ItemType Directory -Path $LocalStateDir -Force | Out-Null
}
@{
    userPid   = $userProc.Id
    adminPid  = $adminProc.Id
    userPort  = $UserPort
    adminPort = $AdminPort
    startedAt = (Get-Date).ToString('o')
} | ConvertTo-Json | Set-Content -LiteralPath $PidFile -Encoding UTF8

function Wait-HttpReady([string]$Url, [int]$TimeoutSeconds = 35) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-WebRequest -Uri $Url -Method Get -MaximumRedirection 0 -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 400) { return $true }
        } catch {
            if ($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -in 302, 303) { return $true }
        }
        Start-Sleep -Milliseconds 600
    }
    return $false
}

Write-Host '[3/3] 等待双端 HTTP 端口就绪...' -ForegroundColor Cyan
$userUrl = "http://127.0.0.1:$UserPort/"
$adminUrl = "http://127.0.0.1:$AdminPort/login"
$uOk = Wait-HttpReady -Url $userUrl
$aOk = Wait-HttpReady -Url $adminUrl

if (-not ($uOk -and $aOk)) {
    Write-Warning "部分端口在超时时间内未返回就绪响应（用户端=$uOk, 管理端=$aOk），请检查最小化窗口中的数据库口令或 MySQL 服务状态。"
} else {
    Write-Host ''
    Write-Host '=== CSUCampusCraft 双端已就绪 ===' -ForegroundColor Green
    Write-Host "  用户端首页 : $userUrl          (演示顾客: alice / bob)"
    Write-Host "  管理端登录 : $adminUrl    (演示管理: admin)"
    Write-Host '  教学口令   : CSUCampusCraft123!'
    Write-Host '  一键停止   : .\start-demo.ps1 -Stop'
    if ($OpenBrowser) {
        Start-Process $userUrl
        Start-Process $adminUrl
    }
}
