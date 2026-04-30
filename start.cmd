@echo off
chcp 65001 >nul
REM 文件说明：项目启动批处理入口。
REM 作用：为 Windows 双击启动提供入口，转交 PowerShell 启动脚本执行。


set "ROOT=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%ROOT%start-project.ps1"
