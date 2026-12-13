@echo off
setlocal
chcp 65001 >nul
title SSH Relay Pro 5.4 - 一键下载部署
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Deploy-SSHRelayPro.ps1" %*
echo.
echo 按任意键关闭窗口...
pause >nul
