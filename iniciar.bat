@echo off
setlocal
echo ============================================================
echo    INICIANDO DIVERTIA - BACKEND E FRONTEND
echo ============================================================
echo.

echo [1/2] Iniciando servidor Python...
if exist "%~dp0.venv\Scripts\python.exe" (
    start "DivertIA - Backend" /D "%~dp0" cmd /k .venv\Scripts\python.exe servidor.py
) else (
    start "DivertIA - Backend" /D "%~dp0" cmd /k python servidor.py
)

echo [2/2] Iniciando frontend React...
start "DivertIA - Frontend" /D "%~dp0front" cmd /k npm.cmd run dev

echo.
echo O frontend estara disponivel em:
echo http://localhost:5173
echo.
pause
endlocal
