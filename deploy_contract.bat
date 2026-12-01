@echo off
title Deploy Kontrak ke Hardhat Local
cd /d "%~dp0blockchain"
echo Melakukan deployment Smart Contract KatalogKuliner ke Hardhat Node lokal...
npx hardhat run scripts/deploy.js --network localhost
echo.
pause
