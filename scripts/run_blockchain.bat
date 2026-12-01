@echo off
title Hardhat Blockchain Node (port 8545)
cd /d "%~dp0..\blockchain"
echo Menjalankan Hardhat Node lokal...
npx hardhat node
pause
