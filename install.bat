@echo off
chcp 65001 >nul
title Downdraft - by lozanovvv_
cd /d "%~dp0"
echo.
echo  Downdraft: установка
echo.
set "PY="
for %%V in (3.12 3.13 3.11) do (
  if not defined PY py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
)
rem by lozanovvv_
if not defined PY (
  echo  Python 3.12 не найден, устанавливаю через winget.
  winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
  set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)
if not exist .venv\Scripts\python.exe %PY% -m venv .venv
if not exist .venv\Scripts\python.exe goto fail
echo  Устанавливаю компоненты. Это займёт несколько минут.
.venv\Scripts\python.exe -m pip install --upgrade pip -q
rem by lozanovvv_
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
where nvidia-smi >nul 2>&1
if not errorlevel 1 (
  echo  Видеокарта NVIDIA найдена, ставлю ускорение распознавания речи.
  .venv\Scripts\python.exe -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12>=9,<10"
)
powershell -NoProfile -Command "$d=(Get-Location).Path;$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Downdraft.lnk');$s.TargetPath=$d+'\.venv\Scripts\pythonw.exe';$s.Arguments=[char]34+$d+'\Downdraft.pyw'+[char]34;$s.WorkingDirectory=$d;$s.IconLocation=$d+'\Downdraft.ico';$s.Save()"
echo.
echo  Кто будет думать?
echo  1 - Claude, нужна подписка Claude
echo  2 - Codex, нужен аккаунт ChatGPT
choice /c 12 /n /m " Нажмите 1 или 2: "
set "ENGINE=claude"
if errorlevel 2 set "ENGINE=codex"
.venv\Scripts\python.exe -m downdraft.setup %ENGINE%
if errorlevel 1 goto fail
if "%ENGINE%"=="claude" call login.bat check
rem by lozanovvv_
start "" .venv\Scripts\pythonw.exe Downdraft.pyw
echo.
echo  Готово. Вызов: Ctrl+Shift+Space. Стоп: двойной Esc.
if "%ENGINE%"=="codex" echo  Осталось войти: значок в трее, правая кнопка, "Войти в аккаунт".
pause
exit /b 0
:fail
echo.
echo  Установка не завершена. Пришлите текст ошибки выше.
pause
rem by lozanovvv_
exit /b 1
