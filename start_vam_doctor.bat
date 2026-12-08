@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title VaM Vault Doctor & FrameGuard (127.0.0.1:17430)

set "PYTHON_CMD="
where py >nul 2>nul && set "PYTHON_CMD=py -3"
if "%PYTHON_CMD%"=="" (
    where python >nul 2>nul && set "PYTHON_CMD=python"
)

if "%PYTHON_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found in PATH.
    echo Install Python 3.10+ from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating local virtual environment in .venv ...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import fastapi, uvicorn, PIL, nacl" >nul 2>nul
if errorlevel 1 (
    echo [2/3] Installing dependencies from requirements.txt ...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install Python dependencies.
        pause
        exit /b 1
    )
)

echo [3/3] Starting VaM Vault Doctor WebUI on http://127.0.0.1:17430 ...
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:17430"
".venv\Scripts\python.exe" -m uvicorn doctor.server:app --host 127.0.0.1 --port 17430
pause
