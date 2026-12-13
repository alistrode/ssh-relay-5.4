#Requires -Version 5.1
<#
.SYNOPSIS
  一键下载并部署 SSH Relay Pro 5.4（Windows x64 自包含整合包）。

.DESCRIPTION
  从 alistrode/ssh-relay-5.4 下载整合包，校验 SHA256，解压到固定目录，安装
  SSHRelayPro-near / SSHRelayPro-far 后台服务（一次 UAC），创建桌面快捷方式并启动。
  下载失败时依次回退到 Release 附件、LFS 直链；校验失败立即终止，不写入任何文件。

.PARAMETER InstallDir
  安装目录，默认 %LOCALAPPDATA%\Programs\SSH Relay Pro 5.4。

.PARAMETER Version
  Release 标签，默认 v5.4.0。

.PARAMETER SkipServices
  不安装 SYSTEM 后台服务，只解压并启动界面。

.PARAMETER NoLaunch
  部署完成后不启动界面。

.PARAMETER Force
  覆盖已存在的安装目录；已安装的旧服务会先被停止并移除。

.PARAMETER Offline
  使用本地整合包 zip 路径，跳过下载但仍执行 SHA256 校验。

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File .\install\Deploy-SSHRelayPro.ps1
#>
[CmdletBinding()]
param(
  [string]$InstallDir = (Join-Path $env:LOCALAPPDATA 'Programs\SSH Relay Pro 5.4'),
  [string]$Version = '5.4.0',
  [switch]$SkipServices,
  [switch]$NoLaunch,
  [switch]$Force,
  [string]$Offline
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Repo = 'alistrode/ssh-relay-5.4'
$Package = 'SSHRelayPro-5.4-win32-x64.zip'
$ExpectedSha256 = '5158F71638FA6BA631252311BA7214F565D42A78A49459208F8AD0BE988E5512'
$ReleaseBase = "https://github.com/$Repo/releases/download/v$Version"
$RawBase = "https://raw.githubusercontent.com/$Repo/main/packages/5.4"
$LfsBase = "https://media.githubusercontent.com/media/$Repo/main/packages/5.4"
$ProfileDir = Join-Path $env:USERPROFILE '.ssh-relay-pro'

function Write-Step([string]$Message) {
  Write-Host ''
  Write-Host "==> $Message" -ForegroundColor Cyan
}

function Assert-WindowsX64 {
  if (-not [Environment]::Is64BitOperatingSystem) {
    throw 'SSH Relay Pro 5.4 整合包仅支持 64 位 Windows。'
  }
  if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
    throw "当前进程架构为 $env:PROCESSOR_ARCHITECTURE，需要 AMD64。"
  }
}

function Get-Sha256([string]$Path) {
  (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()
}

function Test-Package([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) { throw "整合包不存在：$Path" }
  $size = (Get-Item -LiteralPath $Path).Length
  if ($size -lt 100MB) {
    throw "整合包大小异常（$size 字节），可能下载到 LFS 指针或错误页面，已终止。"
  }
  $actual = Get-Sha256 $Path
  if ($actual -ne $ExpectedSha256) {
    throw "SHA256 校验失败。`n  期望：$ExpectedSha256`n  实际：$actual`n文件可能损坏或被替换，未做任何安装。"
  }
  Write-Host "    SHA256 校验通过：$actual" -ForegroundColor Green
}

function Save-Package([string]$Destination) {
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  $urls = @(
    "$ReleaseBase/$Package",
    "$LfsBase/$Package",
    "$RawBase/$Package"
  )
  $lastError = $null
  foreach ($url in $urls) {
    try {
      Write-Host "    下载：$url"
      Invoke-WebRequest -Uri $url -OutFile $Destination -UseBasicParsing -TimeoutSec 1800
      if ((Get-Item -LiteralPath $Destination).Length -lt 100MB) {
        throw '下载内容不是完整整合包'
      }
      Write-Host ('    下载完成：{0:N1} MB' -f ((Get-Item -LiteralPath $Destination).Length / 1MB)) -ForegroundColor Green
      return $url
    } catch {
      $lastError = $_.Exception.Message
      Write-Warning "    该来源失败：$lastError"
      Remove-Item -LiteralPath $Destination -Force -ErrorAction SilentlyContinue
    }
  }
  throw "所有下载来源均失败。最后一次错误：$lastError"
}

function Stop-Existing([string]$Target) {
  $markers = @(
    (Join-Path $Target 'Uninstall-Services.cmd'),
    (Join-Path $Target 'resources\app\scripts\uninstall-services.cjs')
  )
  foreach ($marker in $markers) {
    if (Test-Path -LiteralPath $marker) {
      if ($marker.EndsWith('.cmd')) { & $marker | Out-Host }
      else {
        $env:ELECTRON_RUN_AS_NODE = '1'
        try { & (Join-Path $Target 'SSHRelayPro.exe') $marker --profile-dir $ProfileDir | Out-Host }
        finally { Remove-Item Env:ELECTRON_RUN_AS_NODE -ErrorAction SilentlyContinue }
      }
      break
    }
  }
  Get-Process -Name 'SSHRelayPro' -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -and $_.Path.StartsWith($Target, [StringComparison]::OrdinalIgnoreCase) } |
    ForEach-Object { $_.Kill(); $_.WaitForExit(10000) | Out-Null }
  Start-Sleep -Seconds 1
}

function New-DesktopShortcut([string]$Target) {
  $desktop = [Environment]::GetFolderPath('Desktop')
  if (-not $desktop) { return }
  $link = Join-Path $desktop 'SSH Relay Pro 5.4.lnk'
  $shell = New-Object -ComObject WScript.Shell
  $shortcut = $shell.CreateShortcut($link)
  $shortcut.TargetPath = Join-Path $Target 'SSHRelayPro.exe'
  $shortcut.Arguments = '--profile-dir "' + $ProfileDir + '"'
  $shortcut.WorkingDirectory = $Target
  $shortcut.IconLocation = (Join-Path $Target 'resources\app\assets\relay.ico') + ',0'
  $shortcut.Description = 'SSH Relay Pro 5.4'
  $shortcut.Save()
  Write-Host "    快捷方式：$link" -ForegroundColor Green
}

Write-Host 'SSH Relay Pro 5.4 · 一键下载部署' -ForegroundColor Green
Write-Host "仓库：https://github.com/$Repo"

Assert-WindowsX64

$work = Join-Path $env:TEMP ('ssh-relay-deploy-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $work -Force | Out-Null
$zip = Join-Path $work $Package
$extract = Join-Path $work 'extract'

try {
  if ($Offline) {
    Write-Step "使用本地整合包：$Offline"
    Copy-Item -LiteralPath $Offline -Destination $zip -Force
  } else {
    Write-Step '下载整合包'
    Save-Package $zip | Out-Null
  }

  Write-Step '校验 SHA256'
  Test-Package $zip

  Write-Step '解压'
  New-Item -ItemType Directory -Path $extract -Force | Out-Null
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  [IO.Compression.ZipFile]::ExtractToDirectory($zip, $extract)
  $root = Get-ChildItem -LiteralPath $extract -Directory | Select-Object -First 1
  if (-not $root -or -not (Test-Path -LiteralPath (Join-Path $root.FullName 'SSHRelayPro.exe'))) {
    throw '解压结果缺少 SSHRelayPro.exe，整合包结构异常。'
  }

  if (Test-Path -LiteralPath $InstallDir) {
    if (-not $Force) {
      throw "安装目录已存在：$InstallDir`n确认要覆盖时加 -Force（会先停止并移除旧服务）。"
    }
    Write-Step '移除旧安装'
    Stop-Existing $InstallDir
    Remove-Item -LiteralPath $InstallDir -Recurse -Force
  }

  Write-Step "安装到 $InstallDir"
  $parent = Split-Path -Parent $InstallDir
  if ($parent -and -not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
  Move-Item -LiteralPath $root.FullName -Destination $InstallDir
  Get-ChildItem -LiteralPath $InstallDir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
  Write-Host '    文件已就位' -ForegroundColor Green

  if (-not $SkipServices) {
    Write-Step '安装后台服务（请在 UAC 对话框中确认）'
    $installer = Join-Path $InstallDir 'Install-Services.cmd'
    $process = Start-Process -FilePath $installer -WorkingDirectory $InstallDir -PassThru -Wait
    if ($process.ExitCode -ne 0) {
      Write-Warning "后台服务安装未完成（exit $($process.ExitCode)）。可稍后在界面“启动与后台”中重试。"
    } else {
      Write-Host '    后台服务已注册' -ForegroundColor Green
    }
  } else {
    Write-Host '    已跳过后台服务安装（-SkipServices）' -ForegroundColor Yellow
  }

  Write-Step '创建桌面快捷方式'
  New-DesktopShortcut $InstallDir

  if (-not $NoLaunch) {
    Write-Step '启动 SSH Relay Pro 5.4'
    # --no-shortcuts：快捷方式已由本脚本创建，避免重复生成未带版本号的入口。
    Start-Process -FilePath (Join-Path $InstallDir 'SSHRelayPro.exe') `
      -ArgumentList @('--no-shortcuts', '--profile-dir', ('"' + $ProfileDir + '"')) `
      -WorkingDirectory $InstallDir
  }

  Write-Host ''
  Write-Host '部署完成。' -ForegroundColor Green
  Write-Host "  安装目录：$InstallDir"
  Write-Host "  连接配置：$ProfileDir"
  Write-Host '  首次使用：远端生成配对码 → 近端输入配对码 → 状态在线'
  Write-Host "  卸载后台服务：$InstallDir\Uninstall-Services.cmd"
} finally {
  if (Test-Path -LiteralPath $work) {
    Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
  }
}
