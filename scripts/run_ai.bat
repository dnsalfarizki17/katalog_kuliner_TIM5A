@echo off
title AI Service FastAPI (port 8100)
cd /d "%~dp0.."
echo Menjalankan AI Service di port 8100...
.\.venv\Scripts\uvicorn.exe service.app:app --app-dir AI --port 8100
pause
