@echo off
title Katalog Kuliner Launcher
echo ======================================================================
echo   MENJALANKAN SEMUA LAYANAN KATALOG KULINER LOKAL
echo ======================================================================
echo.

cd /d "%~dp0"

echo [1/4] Menjalankan Hardhat Blockchain Node (port 8545)...
start "1. Blockchain (Hardhat 8545)" "%~dp0scripts\run_blockchain.bat"

echo Menunggu Hardhat Node siap...
ping 127.0.0.1 -n 5 >nul

echo Melakukan deployment Smart Contract KatalogKuliner ke node lokal...
cd /d "%~dp0blockchain"
call npx hardhat run scripts/deploy.js --network localhost
cd /d "%~dp0"

echo [2/4] Menjalankan AI Service FastAPI (port 8100)...
start "2. AI Service (FastAPI 8100)" "%~dp0scripts\run_ai.bat"

ping 127.0.0.1 -n 3 >nul

echo [3/4] Menjalankan Backend API FastAPI (port 8000)...
start "3. Backend API (FastAPI 8000)" "%~dp0scripts\run_backend.bat"

ping 127.0.0.1 -n 3 >nul

echo [4/4] Menjalankan Frontend React Vite (port 5173)...
start "4. Frontend (Vite 5173)" "%~dp0scripts\run_frontend.bat"

ping 127.0.0.1 -n 3 >nul

echo.
echo Membuka browser ke http://localhost:5173 ...
start http://localhost:5173

echo.
echo ======================================================================
echo   SEMUA LAYANAN TELAH DIJALANKAN:
echo   - Frontend:    http://localhost:5173
echo   - Backend API: http://localhost:8000/docs
echo   - AI Service:  http://localhost:8100/health
echo   - Blockchain:  http://127.0.0.1:8545
echo ======================================================================
