@echo off
setlocal
echo ============================================================
echo    INICIANDO DIVERTIDA MENTE - BACKEND E FRONTEND
echo ============================================================
echo.

echo [1/2] Iniciando servidor Python...
start "Divertida Mente - Backend" /D "%~dp0" cmd /k python servidor.py

echo [2/2] Iniciando frontend React...
start "Divertida Mente - Frontend" /D "%~dp0front" cmd /k npm.cmd run dev

echo.
echo O frontend estara disponivel em:
echo http://localhost:5173
echo.
pause
endlocal
