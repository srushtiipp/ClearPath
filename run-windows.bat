@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================
echo   ClearPath - Windows Setup ^& Launcher
echo ============================================
echo.

REM --- 1. Check Python ---
set "PY_CMD="
where python >nul 2>nul
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PY_CMD=py -3"
    )
)
if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found on PATH.
    echo Install Python from https://www.python.org/downloads/ ^(check "Add python.exe to PATH"^).
    pause
    exit /b 1
)

REM --- 2. Check Node.js / npm ---
where npm >nul 2>nul
if not %errorlevel%==0 (
    echo [ERROR] Node.js / npm was not found on PATH.
    echo Install Node.js 18+ LTS from https://nodejs.org/
    pause
    exit /b 1
)

REM --- 3. Setup Python venv & dependencies ---
if not exist "backend\.venv\Scripts\python.exe" (
    echo [1/4] Creating Python virtual environment...
    %PY_CMD% -m venv "backend\.venv"
    if not %errorlevel%==0 (
        echo [ERROR] Failed to create backend\.venv
        pause
        exit /b 1
    )
)

echo [2/4] Installing/checking backend dependencies...
"backend\.venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>nul
"backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"
if not %errorlevel%==0 (
    echo [ERROR] Failed to install backend dependencies.
    pause
    exit /b 1
)

REM --- 4. Setup backend\.env ---
if not exist "backend\.env" (
    copy "backend\.env.example" "backend\.env" >nul
    echo.
    echo [ACTION REQUIRED] Created backend\.env from backend\.env.example.
    echo Please paste your Gemini API key into backend\.env ^(AI extraction needs it^).
    echo Opening backend\.env in Notepad...
    start /wait notepad "backend\.env"
) else (
    findstr /C:"GEMINI_API_KEY=your_key_here" "backend\.env" >nul
    if %errorlevel%==0 (
        echo.
        echo [WARNING] backend\.env still has GEMINI_API_KEY=your_key_here.
        echo AI description extraction will fail until you add your Gemini key from https://aistudio.google.com
    )
)

REM --- 5. Setup frontend dependencies ---
if not exist "frontend\node_modules" (
    echo [3/4] Installing frontend dependencies ^(npm install^)...
    pushd "frontend"
    call npm install
    set "NPM_ERR=%errorlevel%"
    popd
    if not "!NPM_ERR!"=="0" (
        echo [ERROR] npm install failed.
        pause
        exit /b 1
    )
)

REM --- 6. Start Backend & Frontend ---
echo [4/4] Starting ClearPath Backend ^(port 8000^) and Frontend ^(port 5173^)...
start "ClearPath Backend" cmd /k "cd /d ""%~dp0backend"" && "".venv\Scripts\python.exe"" -m uvicorn app.main:app --reload --port 8000"
timeout /t 3 /nobreak >nul
start "ClearPath Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"
timeout /t 3 /nobreak >nul

start "" "http://localhost:5173"
echo.
echo ClearPath is running!
echo   Frontend: http://localhost:5173
echo   Backend:  http://localhost:8000/docs
echo.
echo Close the two opened terminal windows when you want to stop the servers.
pause
