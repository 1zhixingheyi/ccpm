<#
Sets Windows portproxy rules to forward localhost ports to the active WSL IP
for ClickHouse (HTTP 8123, TCP 9000). Requires PowerShell as Administrator.

Usage:
  - Right-click PowerShell and "Run as administrator"
  - powershell -ExecutionPolicy Bypass -File scripts/windows/setup_wsl_clickhouse_portproxy.ps1

This script:
  1) Detects current WSL IPv4 address
  2) Removes old portproxy rules for 8123/9000 on 127.0.0.1
  3) Adds new rules pointing to the detected WSL IP
  4) Verifies connectivity
#>

param(
  [int]$HttpPort = 8123,
  [int]$TcpPort = 9000
)

function Require-Admin {
  $currentIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
  $principal = New-Object Security.Principal.WindowsPrincipal($currentIdentity)
  if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "Please run this script in an elevated PowerShell (Run as administrator)."
    exit 1
  }
}

function Get-WSLIPv4 {
  try {
    $ips = (wsl.exe hostname -I) -split '\s+' | Where-Object { $_ -match '^(\d+\.){3}\d+$' }
    if (-not $ips -or $ips.Count -eq 0) { throw 'No WSL IPv4 found' }
    return $ips[0]
  } catch {
    Write-Error "Failed to detect WSL IPv4: $_"
    exit 1
  }
}

function Set-PortProxy($ListenPort, $ConnectIP, $ConnectPort) {
  # Remove old rule if exists
  netsh interface portproxy delete v4tov4 listenaddress=127.0.0.1 listenport=$ListenPort | Out-Null
  # Add new rule
  $rc = (netsh interface portproxy add v4tov4 listenaddress=127.0.0.1 listenport=$ListenPort connectaddress=$ConnectIP connectport=$ConnectPort)
  if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to add portproxy for port $ListenPort -> ${ConnectIP}:$ConnectPort. Output: $rc"
    exit 1
  }
}

function Test-Http($Url) {
  try {
    $res = Invoke-WebRequest -Uri $Url -Method Post -Body 'SELECT 1' -TimeoutSec 5
    return $res.StatusCode -eq 200
  } catch { return $false }
}

function Test-Tcp($Host, $Port) {
  try {
    $r = Test-NetConnection -ComputerName $Host -Port $Port -WarningAction SilentlyContinue
    return $r.TcpTestSucceeded
  } catch { return $false }
}

Require-Admin

Write-Host "Detecting WSL IPv4..." -ForegroundColor Cyan
$wslIp = Get-WSLIPv4
Write-Host "WSL IPv4: $wslIp" -ForegroundColor Green

Write-Host "Configuring portproxy for 8123 (HTTP) and 9000 (TCP)..." -ForegroundColor Cyan
Set-PortProxy -ListenPort $HttpPort -ConnectIP $wslIp -ConnectPort $HttpPort
Set-PortProxy -ListenPort $TcpPort  -ConnectIP $wslIp -ConnectPort $TcpPort

Write-Host "Verifying localhost connectivity..." -ForegroundColor Cyan
$httpOk = Test-Http "http://127.0.0.1:$HttpPort/?user=default&password=860721&database=lianghua_clickhouse"
$tcpOk  = Test-Tcp "127.0.0.1" $TcpPort

Write-Host "HTTP(8123): $httpOk  TCP(9000): $tcpOk" -ForegroundColor Yellow
if (-not $httpOk -or -not $tcpOk) {
  Write-Warning "Connectivity check failed. Ensure ClickHouse is running in WSL and listening on 0.0.0.0:$HttpPort/$TcpPort."
  exit 2
}

Write-Host "Portproxy configured and verified successfully." -ForegroundColor Green

