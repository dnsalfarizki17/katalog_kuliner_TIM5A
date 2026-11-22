# Scripts — Katalog Kuliner P7

Folder ini berisi script utilitas untuk verifikasi, bukan script produksi.

## `verify_local.ps1`

Script verifikasi lokal untuk Windows PowerShell.

Jalankan dari root repository:
```powershell
.\scripts\verify_local.ps1
```

Script ini akan:
1. Memeriksa ketersediaan runtime (Node.js, Python, Git, npm)
2. Menginstall dependency jika belum ada (npm ci, pip install)
3. Menjalankan Smart Contract test (`npx hardhat test`)
4. Menjalankan Sepolia preflight offline (`preflight-sepolia.js`)
5. Menjalankan Backend test (`pytest`)
6. Menjalankan AI test (`pytest AI/tests`)
7. Menjalankan Frontend build (`npm run build`)
8. Memeriksa keamanan (credential di source code)
9. Menyimpan hasil ke `verify_result_<timestamp>.txt`

**Catatan:**
- Tidak ada deployment atau transaksi jaringan publik
- AI test menggunakan data sintetis SMOKE (bukan kuliner nyata)
- Backend IPFS/LLM test menggunakan server HTTP tiruan
- Chain e2e test dilewati otomatis jika node Hardhat tidak tersedia

## Perintah manual (jika ingin jalankan satu per satu)

```powershell
# Dari root katalog-kuliner/

# 1. Install dependency
cd blockchain; npm ci; cd ..
cd frontend; npm ci; cd ..
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt -r AI\requirements.txt

# 2. Smart Contract
cd blockchain
npx hardhat test          # target: 28/28
npx hardhat coverage      # target: 100%
npx hardhat run scripts/preflight-sepolia.js  # preflight Sepolia (offline)
cd ..

# 3. Backend
cd backend
python -m pytest tests -q  # target: 56/56 (chain e2e dilewati jika npx tidak ada)
cd ..

# 4. AI
python -m pytest AI/tests -q  # target: 20/20 (data sintetis SMOKE)

# 5. Frontend
cd frontend
npm run build              # target: sukses
cd ..

# 6. E2E (butuh semua stack berjalan)
# Start: uvicorn backend, hardhat node, AI service, frontend dev server
python e2e/run_e2e.py      # target: 49/49
```
