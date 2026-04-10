@echo off
title RAG Test Assistant
echo ==========================================
echo   RAG Test Assistant - Starting...
echo ==========================================
echo.

:: Start backend
echo [1/2] Starting Backend (FastAPI on port 8000)...
start "RAG Backend" cmd /k "cd /d d:\RAG_MCP && backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000"

:: Wait a moment for backend to begin loading
timeout /t 3 /nobreak >nul

:: Start frontend
echo [2/2] Starting Frontend (Vite on port 5174)...
start "RAG Frontend" cmd /k "cd /d d:\RAG_MCP\frontend && npm run dev"

echo.
echo ==========================================
echo   Both servers starting!
echo.
echo   Frontend: http://localhost:5174
echo   Backend:  http://localhost:8000
echo.
echo   (Backend takes ~1-2 min on first load
echo    while the embedding model initializes)
echo ==========================================
echo.
echo You can close this window. The servers
echo run in their own windows.
pause
