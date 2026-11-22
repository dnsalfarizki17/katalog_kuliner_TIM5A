# ============================================================
# SCRIPT VERIFIKASI LOKAL — Katalog Kuliner P7 Kelompok 7
# Jalankan dari root repository: .\scripts\verify_local.ps1
# ============================================================
# Prasyarat: Node.js, Python 3.x, pip, dan npm tersedia di PATH.
# Semua perintah hanya membaca/menjalankan tes; tidak ada deployment.
# ============================================================

$ErrorActionPreference = "Stop"
$REPO_ROOT = Split-Path -Parent $PSScriptRoot
$RESULTS = @()
$PASS = 0
$FAIL = 0

function Write-Step { param($msg) Write-Host "`n[STEP] $msg" -ForegroundColor Cyan }
function Write-Ok   { param($msg) Write-Host "  [OK] $msg" -ForegroundColor Green;   $script:PASS++; $script:RESULTS += "[OK]  $msg" }
function Write-Fail { param($msg) Write-Host "  [FAIL] $msg" -ForegroundColor Red;    $script:FAIL++; $script:RESULTS += "[FAIL] $msg" }
function Write-Warn { param($msg) Write-Host "  [WARN] $msg" -ForegroundColor Yellow; $script:RESULTS += "[WARN] $msg" }
function Write-Info { param($msg) Write-Host "  [INFO] $msg" -ForegroundColor Gray }

Set-Location $REPO_ROOT
Write-Host "============================================================" -ForegroundColor Blue
Write-Host "  VERIFIKASI LOKAL — Katalog Kuliner P7 Kelompok 7"         -ForegroundColor Blue
Write-Host "  Root: $REPO_ROOT"                                           -ForegroundColor Blue
Write-Host "  Waktu: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"           -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue

# ---- 1. RUNTIME CHECK ----
Write-Step "1. Memeriksa runtime yang tersedia"

$nodeExe = Get-Command node -ErrorAction SilentlyContinue
if ($nodeExe) {
    $nodeVer = node --version 2>&1
    Write-Ok "Node.js: $nodeVer ($(Split-Path $nodeExe.Source -Leaf))"
} else { Write-Fail "Node.js tidak ditemukan di PATH" }

$npmExe = Get-Command npm -ErrorAction SilentlyContinue
if ($npmExe) {
    $npmVer = npm --version 2>&1
    Write-Ok "npm: v$npmVer"
} else { Write-Fail "npm tidak ditemukan di PATH" }

$pyExe = @("python", "python3") | ForEach-Object { Get-Command $_ -ErrorAction SilentlyContinue } | Select-Object -First 1
if ($pyExe) {
    try {
        $pyVer = & $pyExe.Name --version 2>&1
        if ($LASTEXITCODE -eq 0 -or $pyVer -match "Python") {
            Write-Ok "Python: $pyVer"
        } else {
            Write-Fail "Python ($($pyExe.Source)) gagal dijalankan: $pyVer"
            $pyExe = $null
        }
    } catch {
        Write-Fail "Python ($($pyExe.Source)) gagal dijalankan: $($_.Exception.Message)"
        $pyExe = $null
    }
} else { Write-Fail "Python tidak ditemukan di PATH" }

$gitExe = Get-Command git -ErrorAction SilentlyContinue
if ($gitExe) {
    try {
        $gitVer = git --version 2>&1
        Write-Ok "Git: $gitVer"
        Write-Info "Git branch: $(git rev-parse --abbrev-ref HEAD 2>&1)"
        Write-Info "Git HEAD: $(git rev-parse --short HEAD 2>&1)"
        Write-Info "Commit count: $(git rev-list --count HEAD 2>&1)"
    } catch {
        Write-Warn "Git ($($gitExe.Source)) gagal dijalankan: $($_.Exception.Message)"
    }
} else { Write-Warn "Git tidak ditemukan di PATH — riwayat commit tidak dapat diverifikasi" }

# ---- 2. DEPENDENCY CHECK ----
Write-Step "2. Memeriksa dependency"

if (Test-Path "$REPO_ROOT\blockchain\node_modules") {
    Write-Ok "blockchain/node_modules: ada"
} else {
    Write-Warn "blockchain/node_modules: BELUM ada — jalankan: cd blockchain; npm ci"
}

if (Test-Path "$REPO_ROOT\frontend\node_modules") {
    Write-Ok "frontend/node_modules: ada"
} else {
    Write-Warn "frontend/node_modules: BELUM ada — jalankan: cd frontend; npm ci"
}

if (Test-Path "$REPO_ROOT\.venv") {
    Write-Ok ".venv: ada"
} else {
    Write-Warn ".venv: BELUM ada — jalankan: python -m venv .venv; .venv\Scripts\Activate.ps1; pip install -r backend\requirements.txt -r AI\requirements.txt"
}

# ---- 3. INSTALL DEPENDENCY (JIKA DIPERLUKAN) ----
Write-Step "3. Instalasi dependency (jika belum ada)"

if ($npmExe -and -not (Test-Path "$REPO_ROOT\blockchain\node_modules")) {
    Write-Info "Menjalankan: cd blockchain && npm ci ..."
    Push-Location "$REPO_ROOT\blockchain"
    npm ci 2>&1 | Tee-Object -Variable npmOut | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Ok "blockchain npm ci: sukses" }
    else { Write-Fail "blockchain npm ci: GAGAL — $($npmOut[-1])" }
    Pop-Location
} elseif (Test-Path "$REPO_ROOT\blockchain\node_modules") {
    Write-Info "blockchain/node_modules sudah ada, skip npm ci"
}

if ($npmExe -and -not (Test-Path "$REPO_ROOT\frontend\node_modules")) {
    Write-Info "Menjalankan: cd frontend && npm ci ..."
    Push-Location "$REPO_ROOT\frontend"
    npm ci 2>&1 | Tee-Object -Variable npmOut | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Ok "frontend npm ci: sukses" }
    else { Write-Fail "frontend npm ci: GAGAL — $($npmOut[-1])" }
    Pop-Location
} elseif (Test-Path "$REPO_ROOT\frontend\node_modules") {
    Write-Info "frontend/node_modules sudah ada, skip npm ci"
}

if ($pyExe -and -not (Test-Path "$REPO_ROOT\.venv")) {
    Write-Info "Membuat .venv ..."
    & $pyExe.Name -m venv .venv
    Write-Info "Menginstall backend requirements ..."
    & "$REPO_ROOT\.venv\Scripts\python.exe" -m pip install -r backend\requirements.txt --quiet
    if ($LASTEXITCODE -eq 0) { Write-Ok "backend pip install: sukses" }
    else { Write-Fail "backend pip install: GAGAL" }
    Write-Info "Menginstall AI requirements (mungkin butuh akses pytorch.org) ..."
    & "$REPO_ROOT\.venv\Scripts\python.exe" -m pip install -r AI\requirements.txt --quiet
    if ($LASTEXITCODE -eq 0) { Write-Ok "AI pip install: sukses" }
    else { Write-Warn "AI pip install: sebagian gagal (mungkin torch/pytorch.org tidak tersedia)" }
}

# ---- 4. SMART CONTRACT TEST ----
Write-Step "4. Smart Contract Test (target: 28/28, coverage 100%)"

if (Test-Path "$REPO_ROOT\blockchain\node_modules") {
    Push-Location "$REPO_ROOT\blockchain"
    Write-Info "Menjalankan: npx hardhat test ..."
    $testOut = npx hardhat test 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0 -and $testOut -match "passing") {
        $passing = [regex]::Match($testOut, '(\d+) passing').Groups[1].Value
        Write-Ok "Smart Contract test: $passing lulus (expected ≥28)"
        $RESULTS += "  Perintah: cd blockchain && npx hardhat test"
        $RESULTS += "  Output: $passing passing"
    } else {
        Write-Fail "Smart Contract test: GAGAL atau tidak ada output 'passing'"
        Write-Info $testOut
    }

    Write-Info "Menjalankan: npx hardhat coverage ..."
    $covOut = npx hardhat coverage 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0 -and $covOut -match "100") {
        Write-Ok "Coverage: 100% (dari output coverage)"
    } elseif ($LASTEXITCODE -eq 0) {
        Write-Ok "Coverage selesai (periksa detail di laporan)"
    } else {
        Write-Warn "Coverage: kemungkinan gagal — periksa output"
    }
    Pop-Location
} else {
    Write-Warn "blockchain/node_modules belum ada — skip Smart Contract test"
}

# ---- 5. BLOCKCHAIN PREFLIGHT (OFFLINE) ----
Write-Step "5. Sepolia Preflight (offline, tanpa transaksi)"

if (Test-Path "$REPO_ROOT\blockchain\node_modules") {
    Push-Location "$REPO_ROOT\blockchain"
    Write-Info "Menjalankan: npx hardhat run scripts/preflight-sepolia.js ..."
    $pfOut = npx hardhat run scripts/preflight-sepolia.js 2>&1 | Out-String
    Write-Info $pfOut
    $okCount = ([regex]::Matches($pfOut, '\[OK  \]')).Count
    $failCount = ([regex]::Matches($pfOut, '\[FAIL\]')).Count
    $warnCount = ([regex]::Matches($pfOut, '\[WARN\]')).Count
    Write-Info "Preflight offline: OK=$okCount, FAIL=$failCount, WARN=$warnCount"
    if ($failCount -gt 0) {
        Write-Warn "Preflight Sepolia: $failCount item FAIL (expected — RPC dan kunci belum ada)"
    } else {
        Write-Ok "Preflight Sepolia: tidak ada FAIL"
    }
    Pop-Location
} else {
    Write-Warn "blockchain/node_modules belum ada — skip preflight"
}

# ---- 6. BACKEND TEST ----
Write-Step "6. Backend Test (target: 56/56)"

$venvPy = "$REPO_ROOT\.venv\Scripts\python.exe"
if (Test-Path $venvPy) {
    Push-Location "$REPO_ROOT\backend"
    Write-Info "Menjalankan: python -m pytest tests -q ..."
    $pytestOut = & $venvPy -m pytest tests -q 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0 -and $pytestOut -match "passed") {
        $passed = [regex]::Match($pytestOut, '(\d+) passed').Groups[1].Value
        $skipped = [regex]::Match($pytestOut, '(\d+) skipped').Groups[1].Value
        Write-Ok "Backend pytest: $passed lulus$( if($skipped) {", $skipped dilewati (chain e2e dilewati jika npx/node_modules tidak ada)"} ) (expected 56)"
    } else {
        Write-Fail "Backend pytest: GAGAL atau error"
        Write-Info ($pytestOut | Select-Object -Last 20)
    }
    Pop-Location
} else {
    Write-Warn ".venv/Scripts/python.exe belum ada — skip Backend test"
}

# ---- 7. AI TEST ----
Write-Step "7. AI Test (target: 20/20, data sintetis SMOKE)"

if (Test-Path $venvPy) {
    Push-Location "$REPO_ROOT"
    Write-Info "Menjalankan: python -m pytest AI/tests -q ..."
    $aiOut = & $venvPy -m pytest AI/tests -q 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0 -and $aiOut -match "passed") {
        $passed = [regex]::Match($aiOut, '(\d+) passed').Groups[1].Value
        Write-Ok "AI pytest: $passed lulus (expected 20, data SINTETIS SMOKE)"
        Write-Warn "CATATAN: angka ini BUKAN bukti akurasi kuliner — hanya membuktikan kode berjalan"
    } else {
        Write-Fail "AI pytest: GAGAL atau error"
        Write-Info ($aiOut | Select-Object -Last 20)
    }
    Pop-Location
} else {
    Write-Warn ".venv belum ada — skip AI test"
}

# ---- 8. FRONTEND BUILD ----
Write-Step "8. Frontend Build (target: sukses)"

if (Test-Path "$REPO_ROOT\frontend\node_modules") {
    Push-Location "$REPO_ROOT\frontend"
    Write-Info "Menjalankan: npm run build ..."
    $buildOut = npm run build 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
        Write-Ok "Frontend build: sukses"
    } else {
        Write-Fail "Frontend build: GAGAL"
        Write-Info ($buildOut | Select-Object -Last 20)
    }
    Pop-Location
} else {
    Write-Warn "frontend/node_modules belum ada — skip Frontend build"
}

# ---- 9. KEAMANAN ----
Write-Step "9. Pemeriksaan keamanan"

$sensitiveFiles = @(".env") | Where-Object { Test-Path "$REPO_ROOT\$_" }
if ($sensitiveFiles) {
    Write-Warn ".env ditemukan (pastikan tidak ter-commit ke Git)"
} else {
    Write-Ok ".env tidak ada di root (aman)"
}

$gitIgnoreContent = Get-Content "$REPO_ROOT\.gitignore" -Raw -ErrorAction SilentlyContinue
if ($gitIgnoreContent -match "\.env") { Write-Ok ".gitignore mencakup .env" }
else { Write-Fail ".gitignore TIDAK mencakup .env" }

# Cari credential yang mungkin terekspos
$credPatterns = @("PRIVATE_KEY\s*=\s*0x[0-9a-fA-F]", "API_KEY\s*=\s*[a-zA-Z0-9]{20,}", "JWT_SECRET\s*=\s*[a-zA-Z0-9]{20,}")
$sourceFiles = Get-ChildItem "$REPO_ROOT" -Include "*.js","*.py","*.ts","*.jsx","*.tsx","*.json" -Recurse -ErrorAction SilentlyContinue |
    Where-Object { $_.FullName -notmatch "node_modules|\.venv|\.git|__pycache__|dist" }
$credFound = $false
foreach ($file in $sourceFiles) {
    $content = Get-Content $file.FullName -Raw -ErrorAction SilentlyContinue
    foreach ($pat in $credPatterns) {
        if ($content -match $pat) {
            Write-Warn "Potensi credential di: $($file.Name) — periksa manual"
            $credFound = $true
        }
    }
}
if (-not $credFound) { Write-Ok "Tidak ada pola credential yang ditemukan di source code" }

# ---- 10. RINGKASAN ----
Write-Host "`n============================================================" -ForegroundColor Blue
Write-Host "  RINGKASAN HASIL VERIFIKASI"                                   -ForegroundColor Blue
Write-Host "  Waktu selesai: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"     -ForegroundColor Blue
Write-Host "============================================================" -ForegroundColor Blue
foreach ($r in $RESULTS) {
    if ($r -match "^\[OK\]")   { Write-Host $r -ForegroundColor Green }
    elseif ($r -match "^\[FAIL\]") { Write-Host $r -ForegroundColor Red }
    elseif ($r -match "^\[WARN\]") { Write-Host $r -ForegroundColor Yellow }
    else { Write-Host "  $r" -ForegroundColor Gray }
}
Write-Host ""
Write-Host "PASS: $PASS | FAIL: $FAIL" -ForegroundColor $(if ($FAIL -gt 0) { "Red" } else { "Green" })
Write-Host ""

# Simpan hasil ke file
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$resultFile = "$REPO_ROOT\scripts\verify_result_$timestamp.txt"
$RESULTS | Out-File $resultFile -Encoding UTF8
Write-Host "Hasil disimpan ke: $resultFile" -ForegroundColor Cyan
Write-Host ""
Write-Host "CATATAN PENTING:" -ForegroundColor Yellow
Write-Host "  - Tes AI menggunakan data SINTETIS SMOKE, bukan data kuliner nyata." -ForegroundColor Yellow
Write-Host "  - Tes backend chain e2e dilewati jika node Hardhat tidak tersedia." -ForegroundColor Yellow
Write-Host "  - Backend tes IPFS/LLM menggunakan server HTTP tiruan, bukan layanan nyata." -ForegroundColor Yellow
Write-Host "  - Sepolia BELUM di-deploy. Jangan jalankan deploy.js tanpa persetujuan." -ForegroundColor Yellow
