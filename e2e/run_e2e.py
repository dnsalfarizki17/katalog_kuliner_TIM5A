#!/usr/bin/env python
"""E2E browser (Playwright) terhadap stack NYATA: node Hardhat lokal + kontrak ter-deploy + backend + AI service + frontend build.

Yang di-shim HANYA ekstensi wallet (window.ethereum): permintaan diteruskan ke akun terbuka milik node Hardhat lokal.
Tidak ada private key pada kode ini. Jaringan = Hardhat lokal (chainId 31337), BUKAN Sepolia.
AI service dijalankan TANPA checkpoint (belum ada dataset) sehingga jalur "model AI tidak tersedia" benar-benar teruji.
LLM tidak dikonfigurasi, sehingga pesan konfigurasi benar-benar teruji.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
NPX = shutil.which("npx.cmd") if os.name == "nt" else (shutil.which("npx") or "npx")
ALEMBIC = str(ROOT / ".venv" / "Scripts" / "alembic.exe") if os.name == "nt" else str(ROOT / ".venv" / "bin" / "alembic")
TMP = Path(tempfile.mkdtemp(prefix="katalog-e2e-"))
SHOTS = ROOT / "e2e" / "screenshots"
SHOTS.mkdir(exist_ok=True)
BASE = "http://127.0.0.1:5173"
procs = []
results = []


def start(cmd, cwd, env=None, name=""):
    kwargs = {"preexec_fn": os.setsid} if os.name != "nt" else {}
    p = subprocess.Popen(cmd, cwd=cwd, env={**os.environ, **(env or {})}, stdout=open(TMP / f"{name}.log", "w"), stderr=subprocess.STDOUT, **kwargs)
    procs.append(p)
    return p


def wait_http(url, timeout=90):
    t = time.time()
    while time.time() - t < timeout:
        try:
            if httpx.get(url, timeout=2).status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"tidak siap: {url}")


def rpc(method, params):
    r = httpx.post("http://127.0.0.1:8545", json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=30).json()
    if "error" in r:
        raise RuntimeError(json.dumps(r["error"]))
    return r["result"]


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("  LULUS  " if cond else "  GAGAL  ") + name + (f"  [{detail}]" if detail and not cond else ""))


WALLET_SHIM = """
(() => {
  const acct = () => localStorage.getItem('__acct');
  const mode = () => localStorage.getItem('__mode') || 'ok';
  const listeners = {};
  window.ethereum = {
    isE2EShim: true,
    on: (evt, cb) => { listeners[evt] = listeners[evt] || []; listeners[evt].push(cb); },
    removeListener: (evt, cb) => { listeners[evt] = (listeners[evt] || []).filter(x => x !== cb); },
    request: async ({ method, params }) => {
      params = params || [];
      if (method === 'eth_requestAccounts' || method === 'eth_accounts') {
        if (mode() === 'disconnected') return [];
        return [acct()];
      }
      if (method === 'wallet_switchEthereumChain') { throw Object.assign(new Error('switch ditolak'), { code: 4902 }); }
      if (mode() === 'wrongnet' && method === 'eth_chainId') return '0x1';
      if ((method === 'eth_sendTransaction') && mode() === 'reject') throw Object.assign(new Error('User rejected the request.'), { code: 4001 });
      if (method === 'eth_sendTransaction') params = [{ ...params[0], from: acct() }];
      return await window.__rpc(method, params);
    },
  };
})();
"""


def main():
    try:
        run()
    finally:
        for p in procs:
            try:
                if os.name != "nt":
                    os.killpg(os.getpgid(p.pid), signal.SIGTERM)
                else:
                    p.terminate()
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
    failed = [r for r in results if not r[1]]
    print(f"\nE2E: {len(results) - len(failed)}/{len(results)} pemeriksaan lulus. Log & DB sementara: {TMP}")
    (ROOT / "e2e" / "last_result.json").write_text(json.dumps([{"name": n, "passed": ok, "detail": d} for n, ok, d in results], indent=2, ensure_ascii=False))
    sys.exit(1 if failed else 0)


def run():
    bc = ROOT / "blockchain"
    start([NPX, "hardhat", "node", "--hostname", "127.0.0.1", "--port", "8545"], bc, name="hardhat")
    wait_http("http://127.0.0.1:8545") if False else None
    for _ in range(90):
        try:
            rpc("eth_chainId", [])
            break
        except Exception:
            time.sleep(1)
    dep = subprocess.run([NPX, "hardhat", "run", "scripts/deploy.js", "--network", "localhost"], cwd=bc, capture_output=True, text=True, timeout=180)
    assert dep.returncode == 0, dep.stdout + dep.stderr
    info = json.loads((bc / "deployments" / "localhost-31337.json").read_text())
    accounts = rpc("eth_accounts", [])
    CURATOR_ACCT, CREATOR_ACCT = accounts[0], accounts[1]

    env = {"DATABASE_URL": f"sqlite:///{TMP / 'e2e.db'}", "STORAGE_DIR": str(TMP / "storage"), "JWT_SECRET": "e2e-secret-0123456789-0123456789", "CONTRACT_ADDRESS": info["address"],
           "CHAIN_ID": "31337", "CHAIN_RPC_URL": "http://127.0.0.1:8545", "IPFS_PROVIDER": "local", "LLM_PROVIDER": "none", "AI_SERVICE_URL": "http://127.0.0.1:8100", "APP_ENV": "development"}
    be = ROOT / "backend"
    subprocess.run([ALEMBIC, "upgrade", "head"], cwd=be, env={**os.environ, **env}, check=True, capture_output=True)
    subprocess.run([PY, "-m", "app.cli", "seed-demo"], cwd=be, env={**os.environ, **env}, check=True, capture_output=True)
    subprocess.run([PY, "-m", "app.cli", "create-curator", "--email", "kurator@e2e.id", "--name", "Kurator E2E", "--password", "kata-sandi-e2e-1"], cwd=be, env={**os.environ, **env}, check=True, capture_output=True)
    start([PY, "-m", "uvicorn", "app.main:app", "--port", "8000"], be, env, "backend")
    start([PY, "-m", "uvicorn", "service.app:app", "--port", "8100", "--app-dir", str(ROOT / "AI")], ROOT / "AI", {"AI_MODELS_DIR": str(TMP / "no-models")}, "ai")
    start([NPX, "vite", "preview", "--port", "5173", "--host", "127.0.0.1"], ROOT / "frontend", name="vite")
    wait_http("http://127.0.0.1:8000/api/health")
    wait_http("http://127.0.0.1:8100/health")
    wait_http(BASE)

    photo = TMP / "foto.jpg"
    Image.new("RGB", (800, 600), (200, 140, 60)).save(photo)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="id-ID")
        ctx.expose_function("__rpc", lambda method, params: rpc(method, params))
        ctx.add_init_script(WALLET_SHIM)
        page = ctx.new_page()
        page.set_default_timeout(20000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)

        def set_wallet(acct, mode="ok"):
            page.evaluate("([a, m]) => { localStorage.setItem('__acct', a); localStorage.setItem('__mode', m); }", [acct, mode])

        def shot(name, full=True):
            page.screenshot(path=str(SHOTS / f"{name}.png"), full_page=full)

        # ---------------- A. Pengunjung ----------------
        print("A. Pengunjung")
        page.goto(BASE)
        expect(page.get_by_role("heading", name=__import__("re").compile(r"Setiap hidangan punya asal.usulnya"))).to_be_visible()
        page.wait_for_selector("[data-testid=dish-card]")
        check("Landing menampilkan koleksi DEMO berlabel", page.locator("[data-testid=dish-card]").count() >= 6 and page.get_by_text("DEMO").first.is_visible())
        # Verifikasi navbar MetaMask
        btn_w = page.locator(".wallet-btn")
        check("Navbar menampilkan tombol Hubungkan Wallet", btn_w.is_visible())
        set_wallet(CREATOR_ACCT)
        btn_w.click()
        page.wait_for_timeout(600)
        check("Navbar menampilkan alamat wallet setelah terhubung", page.locator(".wallet-connected-btn").is_visible())
        page.locator(".wallet-connected-btn").click()
        page.wait_for_timeout(400)
        check("Dropdown wallet menampilkan opsi Putuskan", page.get_by_role("button", name="Putuskan Wallet").is_visible())
        page.get_by_role("button", name="Putuskan Wallet").click()
        page.wait_for_timeout(400)
        check("Wallet berhasil diputuskan dari navbar", page.locator(".wallet-btn").is_visible())
        page.wait_for_timeout(1300)
        shot("01-landing")
        page.goto(f"{BASE}/galeri")
        page.wait_for_selector("[data-testid=dish-card]")
        n_all = page.locator("[data-testid=dish-card]").count()
        page.get_by_role("button", name="Nasi Kuning Samarinda").click()
        page.wait_for_timeout(700)
        n_cat = page.locator("[data-testid=dish-card]").count()
        check("Filter kategori mengurangi hasil", 0 < n_cat < n_all, f"{n_cat}/{n_all}")
        page.get_by_role("button", name="Semua").click()
        page.get_by_label("Cari hidangan").fill("Contoh 3")
        page.wait_for_timeout(900)
        check("Pencarian bekerja", page.locator("[data-testid=dish-card]").count() == 1)
        page.get_by_label("Cari hidangan").fill("zzz-tidak-ada")
        page.wait_for_timeout(900)
        check("Pencarian kosong menampilkan pesan", page.get_by_test_id("empty").is_visible())
        page.goto(f"{BASE}/galeri")
        page.locator("[data-testid=dish-card]").first.click()
        expect(page.get_by_test_id("chain")).to_be_visible()
        txt = page.get_by_test_id("chain").inner_text()
        check("Detail: rantai bukti jujur (belum diterbitkan)", "Belum diterbitkan" in txt and "terkonfirmasi" not in txt.lower(), txt.replace("\n", " "))
        check("Detail: tidak ada klaim Published", "Diterbitkan on-chain" not in page.content())
        shot("02-detail-demo")
        wid = page.locator(".catalog-no").first.inner_text()
        page.goto(f"{BASE}/verifikasi/{wid}")
        expect(page.get_by_test_id("not-published")).to_be_visible()
        check("Verifikasi karya belum terbit: tanpa data blockchain", "Token ID" not in page.content())
        page.goto(f"{BASE}/kreator")
        expect(page.get_by_role("heading", name="Masuk")).to_be_visible()
        check("Rute kreator tanpa login diarahkan ke Masuk", True)

        # ---------------- B. Kreator ----------------
        print("B. Kreator: pengajuan")
        page.goto(f"{BASE}/daftar")
        page.get_by_label("Nama tampilan").fill("Kreator Uji E2E")
        page.get_by_label("Email").fill("kreator@e2e.id")
        page.get_by_label("Kata sandi").fill("kata-sandi-e2e-1")
        page.get_by_role("button", name="Buat akun").click()
        expect(page.get_by_role("heading", name="Dashboard kreator")).to_be_visible()
        check("Daftar & masuk sebagai kreator", "kreator" in page.get_by_test_id("whoami").inner_text())
        check("Dashboard kreator kosong memberi ajakan", page.get_by_test_id("empty-mine").is_visible())
        page.goto(f"{BASE}/kurator")
        expect(page.get_by_text("hanya untuk peran kurator")).to_be_visible()
        check("Kreator tidak dapat membuka halaman kurator", True)
        # backend menolak walau UI dilewati
        tok = page.evaluate("localStorage.getItem('kkl_token')")
        check("Backend menolak kreator pada API kurator (403)", httpx.get(f"{BASE}/api/curation/queue", headers={"Authorization": f"Bearer {tok}"}).status_code == 403)

        # pengajuan tanpa wallet harus ditolak
        page.goto(f"{BASE}/kreator/karya/baru")
        page.get_by_label("Nama hidangan").fill("Hidangan Uji E2E")
        page.get_by_label("Asal daerah").fill("Daerah Uji")
        page.get_by_label("Kategori").select_option("ayam-cincane")
        page.get_by_label("Cerita kuliner").fill("Cerita uji yang ditulis oleh kreator.")
        page.get_by_label("Rujukan sumber 1").fill("Wawancara uji dengan narasumber")
        page.get_by_label("Fakta 1").fill("Fakta uji pertama.")
        page.get_by_role("button", name="Tambah fakta").click()
        page.get_by_label("Fakta 2").fill("Fakta uji kedua.")
        page.get_by_label("Sumber fakta").first.select_option("0")
        page.get_by_label("Sumber fakta").nth(1).select_option("0")
        page.get_by_label("Nama kontributor (atribusi)").fill("Kontributor Uji")
        page.get_by_label("Saya setuju nama kontributor").check() if page.get_by_label("Saya setuju nama kontributor", exact=False).count() else page.locator("input[type=checkbox]").check()
        page.get_by_label("Lisensi / izin penggunaan").select_option("CC-BY-4.0")
        page.get_by_role("button", name="Simpan dan lanjut unggah foto").click()
        expect(page.locator("#file")).to_be_visible()
        main_wid = page.get_by_role("heading", level=1).inner_text().replace("Karya", "").strip()
        check("ID karya baru berformat FOOD-###", main_wid.startswith("FOOD-"), main_wid)
        shot("03-editor")
        page.locator("#file").set_input_files(str(photo))
        expect(page.get_by_test_id("photo-item")).to_have_count(1)
        check("Unggah foto berhasil", True)
        page.locator("#file").set_input_files(str(TMP / "foto.jpg"))
        page.wait_for_timeout(600)
        check("Foto duplikat ditolak dengan pesan", page.get_by_role("alert").filter(has_text="sudah diunggah").count() == 1)
        bad = TMP / "rusak.jpg"
        bad.write_bytes(b"bukan gambar sama sekali")
        page.locator("#file").set_input_files(str(bad))
        expect(page.get_by_role("alert").filter(has_text="bukan gambar")).to_be_visible()
        check("Berkas rusak ditolak dengan pesan jelas", True)
        page.get_by_role("button", name="Jalankan klasifikasi").click()
        expect(page.get_by_role("alert").filter(has_text="AI")).to_be_visible()
        check("Model AI tidak tersedia: pesan jelas, tidak ada prediksi palsu", page.locator("[data-testid^=pred-]").count() == 0)
        page.get_by_role("button", name="Buat draf").click()
        expect(page.get_by_test_id("llm-msg")).to_contain_text("LLM_API_KEY")
        check("LLM belum dikonfigurasi: pesan konfigurasi jelas", True)
        page.get_by_role("button", name="Ajukan ke kurator").click()
        expect(page.get_by_role("alert").filter(has_text="wallet")).to_be_visible()
        check("Pengajuan ditolak sebelum wallet terverifikasi", True)
        shot("04-submit-blocked")

        # hubungkan wallet kreator
        page.goto(f"{BASE}/kreator")
        set_wallet(CREATOR_ACCT)
        page.get_by_role("button", name="Hubungkan dan verifikasi wallet").click()
        expect(page.get_by_test_id("wallet-address")).to_have_text(__import__("eth_utils").to_checksum_address(CREATOR_ACCT))
        check("Wallet kreator terverifikasi lewat tanda tangan pesan", True)
        page.get_by_role("link", name="Hidangan Uji E2E").click()
        page.get_by_role("button", name="Ajukan ke kurator").click()
        expect(page.get_by_test_id("status-badge").first).to_have_text("Diajukan")
        check("Pengajuan berhasil -> status Diajukan", True)
        shot("05-submitted")

        # ---------------- C. Kurator ----------------
        print("C. Kurator: tinjau, setujui, terbitkan")
        page.get_by_role("button", name="Keluar").click()
        page.goto(f"{BASE}/masuk")
        page.get_by_label("Email").fill("kurator@e2e.id")
        page.get_by_label("Kata sandi").fill("kata-sandi-e2e-1")
        page.get_by_role("button", name="Masuk").click()
        expect(page.get_by_role("heading", name="Dashboard kurator")).to_be_visible()
        set_wallet(CURATOR_ACCT)
        page.get_by_role("button", name="Hubungkan dan verifikasi wallet").click()
        expect(page.get_by_test_id("wallet-address")).to_be_visible()
        check("Wallet kurator terverifikasi", True)
        page.get_by_role("button", name="Diajukan").click()
        page.get_by_role("link", name="Hidangan Uji E2E").click()
        expect(page.get_by_test_id("no-ai")).to_be_visible()
        check("Kurator melihat tanpa hasil AI (model tidak tersedia)", True)
        page.get_by_role("button", name="Mulai tinjau").click()
        page.get_by_role("button", name="Minta revisi").click()
        expect(page.get_by_role("alert").filter(has_text="Catatan wajib")).to_be_visible()
        check("Revisi tanpa catatan ditolak", True)
        page.get_by_label("Catatan untuk kreator").fill("Lengkap, siap terbit.")
        page.get_by_role("button", name="Setujui").click()
        expect(page.get_by_test_id("status-badge").first).to_contain_text("Disetujui")
        shot("06-approved")
        page.get_by_role("button", name="Terbitkan sebagai token").click()
        expect(page.get_by_text("Token #1 diterbitkan dan terkonfirmasi.")).to_be_visible(timeout=60000)
        check("Publikasi sukses: status Diterbitkan hanya setelah transaksi terkonfirmasi", page.get_by_test_id("status-badge").first.inner_text().startswith("Diterbitkan"))
        shot("07-published")
        d = httpx.get(f"{BASE}/api/gallery/{main_wid}").json()
        check("Backend memiliki aset on-chain dengan tx hash nyata", d["asset"] and d["asset"]["mint_tx_hash"].startswith("0x") and d["asset"]["gas_used"] > 0)
        rc = rpc("eth_getTransactionReceipt", [d["asset"]["mint_tx_hash"]]) if d["asset"] else None
        check("Receipt transaksi ada di node Hardhat dan statusnya sukses", rc and rc["status"] == "0x1" and int(rc["gasUsed"], 16) == d["asset"]["gas_used"])

        # ---------------- D. Verifikasi publik ----------------
        print("D. Verifikasi")
        page.get_by_role("button", name="Keluar").click()
        page.goto(f"{BASE}/verifikasi/{main_wid}")
        expect(page.get_by_test_id("verify-fields")).to_be_visible()
        vt = page.get_by_test_id("verify-fields").inner_text()
        for label in ("Token ID", "Pemilik token saat ini", "Alamat kreator", "Alamat Smart Contract", "CID metadata IPFS", "Token URI", "Chain ID", "Status transaksi", "Transaction hash", "GasUsed"):
            check(f"Verifikasi menampilkan {label}", label in vt)
        check("Pemilik token = alamat kreator", __import__("eth_utils").to_checksum_address(CREATOR_ACCT) in vt)
        page.get_by_role("button", name="Periksa berkas IPFS").click()
        expect(page.get_by_test_id("ipfs-result")).to_contain_text("dapat diakses")
        check("Pemeriksaan IPFS: metadata sama dengan yang tercatat", True)
        shot("08-verify")
        page.goto(f"{BASE}/karya/{main_wid}")
        chain_txt = page.get_by_test_id("chain").inner_text()
        check("Detail karya terbit: rantai bukti lengkap", "Token #1 terkonfirmasi" in chain_txt)

        # ---------------- E. Kegagalan wallet ----------------
        print("E. Kegagalan wallet (penolakan, jaringan salah, wallet terputus)")
        # siapkan dua karya approved lewat API (alur API sudah teruji di tes backend)
        def approved_via_api(name):
            h = {"Authorization": f"Bearer {httpx.post(f'{BASE}/api/auth/login', json={'email': 'kreator@e2e.id', 'password': 'kata-sandi-e2e-1'}).json()['access_token']}"}
            base_body = {"name": name, "origin_region": "Daerah Uji", "category_slug": "nasi-kuning-samarinda", "story": "Cerita.", "license_code": "CC-BY-4.0", "contributor_name": "K", "public_consent": True,
                         "sources": [{"citation": "Sumber uji"}], "facts": [{"kind": "bahan", "text": "Fakta A", "source_index": 0}, {"kind": "bahan", "text": "Fakta B", "source_index": 0}]}
            did = httpx.post(f"{BASE}/api/dishes", json=base_body, headers=h).json()["id"]
            im = TMP / f"{name}.jpg"
            Image.new("RGB", (400, 300), (abs(hash(name)) % 255, 90, 160)).save(im)
            httpx.post(f"{BASE}/api/dishes/{did}/images", files={"file": (im.name, im.read_bytes(), "image/jpeg")}, headers=h).raise_for_status()
            httpx.post(f"{BASE}/api/dishes/{did}/submit", headers=h).raise_for_status()
            kh = {"Authorization": f"Bearer {httpx.post(f'{BASE}/api/auth/login', json={'email': 'kurator@e2e.id', 'password': 'kata-sandi-e2e-1'}).json()['access_token']}"}
            httpx.post(f"{BASE}/api/curation/dishes/{did}/start-review", headers=kh).raise_for_status()
            httpx.post(f"{BASE}/api/curation/dishes/{did}/approve", headers=kh, json={}).raise_for_status()
            return did

        def login_curator():
            page.goto(f"{BASE}/masuk")
            page.get_by_label("Email").fill("kurator@e2e.id")
            page.get_by_label("Kata sandi").fill("kata-sandi-e2e-1")
            page.get_by_role("button", name="Masuk").click()
            expect(page.get_by_role("heading", name="Dashboard kurator")).to_be_visible()

        login_curator()
        for mode, expected, label in (("reject", "menolak", "Pengguna menolak transaksi"), ("wrongnet", "jaringan", "Jaringan wallet salah"), ("disconnected", "akun", "Wallet terputus")):
            did = approved_via_api(f"Karya {mode}")
            set_wallet(CURATOR_ACCT, mode)
            page.goto(f"{BASE}/kurator/karya/{did}")
            page.get_by_role("button", name="Terbitkan sebagai token").click()
            msg = page.get_by_test_id("publish-msg")
            expect(msg).to_contain_text(expected, ignore_case=True)
            page.wait_for_timeout(500)
            page.reload()
            st = page.get_by_test_id("status-badge").first.inner_text()
            check(f"{label}: status kembali Disetujui, bukan Diterbitkan", st.startswith("Disetujui"), st)
            api_d = httpx.get(f"{BASE}/api/verify/FOOD-{did:03d}").json()
            check(f"{label}: tidak ada bukti blockchain", api_d["published"] is False and api_d["asset"] is None)
            if mode == "reject":
                shot("09-rejected-tx")

        # ---------------- F. Mobile & kesalahan konsol ----------------
        print("F. Responsif & konsol")
        m = browser.new_context(viewport={"width": 390, "height": 800}, locale="id-ID")
        mp = m.new_page()
        mp.goto(BASE)
        mp.wait_for_selector("[data-testid=dish-card]")
        mp.wait_for_timeout(1300)
        sw = mp.evaluate("document.documentElement.scrollWidth")
        check("Mobile: tidak ada scroll horizontal pada landing", sw <= 392, str(sw))
        mp.screenshot(path=str(SHOTS / "10-mobile-landing.png"), full_page=False)
        mp.goto(f"{BASE}/karya/{main_wid}")
        mp.wait_for_selector("[data-testid=chain]")
        check("Mobile: tidak ada scroll horizontal pada detail", mp.evaluate("document.documentElement.scrollWidth") <= 392)
        mp.screenshot(path=str(SHOTS / "11-mobile-detail.png"), full_page=False)
        check("Tidak ada error JavaScript pada konsol", not errors, "; ".join(errors[:3]))
        browser.close()


if __name__ == "__main__":
    main()
