@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "ANTHROPIC_API_KEY="
set "CC=.venv\Lib\site-packages\claude_agent_sdk\_bundled\claude.exe"
if "%1"=="check" (
  "%CC%" auth status >nul 2>&1 && exit /b 0
)
echo  Откроется браузер. Войдите в аккаунт Claude с подпиской.
"%CC%" auth login
rem by lozanovvv_
