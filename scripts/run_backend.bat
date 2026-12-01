@echo off
title Backend API FastAPI (port 8000)
cd /d "%~dp0..\backend"
echo Menjalankan Backend API di port 8000...
..\.venv\Scripts\uvicorn.exe app.main:app --port 8000 --reload
pause
