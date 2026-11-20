/**
 * Pemeriksaan kesiapan deployment (HANYA MEMBACA, tidak pernah mengirim transaksi).
 *  - Mode offline (default): memvalidasi konfigurasi .env dan artefak kompilasi, tanpa koneksi jaringan.
 *  - Mode online (opsional, `provider` diberikan): membaca chainId, saldo, dan estimasi gas dari RPC.
 * Keluaran TIDAK pernah memuat private key maupun URL RPC lengkap (URL RPC sering mengandung API key); hanya host dan alamat publik.
 */
const fs = require("fs");
const path = require("path");
const { ethers } = require("ethers");

const SEPOLIA_CHAIN_ID = 11155111;
const EIP170_LIMIT = 24576;
const ROOT = path.resolve(__dirname, "..", "..");

function add(checks, name, status, detail) {
  checks.push({ name, status, detail });
}

async function preflight(env, { provider = null, expectedChainId = SEPOLIA_CHAIN_ID, artifactPath } = {}) {
  const checks = [];
  let deployerAddress = null;

  // --- RPC ---
  const rpc = (env.SEPOLIA_RPC_URL || "").trim();
  if (!rpc) add(checks, "SEPOLIA_RPC_URL", "fail", "belum diisi (isi dengan URL RPC Sepolia dari penyedia pilihan kelompok)");
  else {
    try {
      const u = new URL(rpc);
      if (u.protocol !== "https:") add(checks, "SEPOLIA_RPC_URL", "fail", "harus https");
      else add(checks, "SEPOLIA_RPC_URL", "ok", `host ${u.host} (URL lengkap sengaja tidak ditampilkan)`);
    } catch {
      add(checks, "SEPOLIA_RPC_URL", "fail", "bukan URL yang valid");
    }
  }

  // --- kunci deployer (akun latihan) ---
  const pk = (env.DEPLOYER_PRIVATE_KEY || "").trim();
  if (!pk) add(checks, "DEPLOYER_PRIVATE_KEY", "fail", "belum diisi (gunakan AKUN LATIHAN tanpa dana nyata; jangan pernah membagikan seed phrase)");
  else if (!/^(0x)?[0-9a-fA-F]{64}$/.test(pk)) add(checks, "DEPLOYER_PRIVATE_KEY", "fail", "format bukan private key 32-byte hex (nilai tidak ditampilkan)");
  else {
    deployerAddress = new ethers.Wallet(pk.startsWith("0x") ? pk : "0x" + pk).address;
    add(checks, "DEPLOYER_PRIVATE_KEY", "ok", `terbaca; alamat deployer ${deployerAddress} (pastikan ini akun latihan)`);
  }

  // --- alamat admin/kurator ---
  for (const k of ["ADMIN_ADDRESS", "CURATOR_ADDRESS"]) {
    const v = (env[k] || "").trim();
    if (!v) add(checks, k, "warn", `kosong -> memakai alamat deployer. Untuk galeri, isi CURATOR_ADDRESS dengan wallet kurator latihan yang akan menandatangani mint.`);
    else if (!ethers.isAddress(v)) add(checks, k, "fail", "bukan alamat Ethereum yang valid");
    else add(checks, k, "ok", ethers.getAddress(v));
  }

  // --- persetujuan eksplisit ---
  add(checks, "CONFIRM_REAL_NETWORK_DEPLOY", env.CONFIRM_REAL_NETWORK_DEPLOY === "yes" ? "warn" : "ok",
    env.CONFIRM_REAL_NETWORK_DEPLOY === "yes" ? "= yes: deploy ke jaringan publik DIIZINKAN oleh skrip deploy" : "belum 'yes' (benar sebelum persetujuan eksplisit diberikan)");

  // --- konfigurasi backend/explorer ---
  add(checks, "CHAIN_ID (backend)", String(env.CHAIN_ID) === String(expectedChainId) ? "ok" : "warn",
    String(env.CHAIN_ID) === String(expectedChainId) ? `${env.CHAIN_ID}` : `saat ini ${env.CHAIN_ID || "(kosong)"}; ubah menjadi ${expectedChainId} SETELAH deployment berhasil`);
  add(checks, "EXPLORER_TX_URL", (env.EXPLORER_TX_URL || "").startsWith("https://sepolia.etherscan.io/tx/") ? "ok" : "warn",
    (env.EXPLORER_TX_URL || "").trim() ? env.EXPLORER_TX_URL : "kosong; isi https://sepolia.etherscan.io/tx/ agar halaman verifikasi menampilkan tautan penjelajah blok");

  // --- artefak ---
  const art = artifactPath || path.join(ROOT, "artifacts", "contracts", "KatalogKuliner.sol", "KatalogKuliner.json");
  let bytecode = null;
  if (!fs.existsSync(art)) add(checks, "Artefak kompilasi", "fail", "belum ada; jalankan `npx hardhat compile`");
  else {
    const a = JSON.parse(fs.readFileSync(art, "utf8"));
    bytecode = a.bytecode;
    const size = (a.deployedBytecode.length - 2) / 2;
    add(checks, "Ukuran kontrak", size <= EIP170_LIMIT ? "ok" : "fail", `${size} byte (batas EIP-170 ${EIP170_LIMIT})`);
    const abiFile = path.join(ROOT, "abi", "KatalogKuliner.json");
    add(checks, "ABI", fs.existsSync(abiFile) ? "ok" : "warn", fs.existsSync(abiFile) ? "abi/KatalogKuliner.json ada (diperbarui oleh deploy.js)" : "belum ada; dibuat oleh deploy.js");
  }

  // --- online (baca saja) ---
  if (provider) {
    try {
      const net = await provider.getNetwork();
      if (Number(net.chainId) !== Number(expectedChainId)) {
        add(checks, "chainId RPC", "fail", `RPC melapor chainId ${net.chainId}, diharapkan ${expectedChainId} (jaringan salah)`);
      } else {
        add(checks, "chainId RPC", "ok", `${net.chainId}`);
        if (deployerAddress) {
          const bal = await provider.getBalance(deployerAddress);
          let est = null;
          if (bytecode) {
            const admin = env.ADMIN_ADDRESS || deployerAddress;
            const cur = env.CURATOR_ADDRESS || deployerAddress;
            const F = new ethers.ContractFactory([], bytecode);
            const args = ethers.AbiCoder.defaultAbiCoder().encode(["address", "address"], [admin, cur]);
            est = await provider.estimateGas({ from: deployerAddress, data: bytecode + args.slice(2) });
          }
          const fee = await provider.getFeeData();
          const price = fee.maxFeePerGas ?? fee.gasPrice ?? 0n;
          const cost = est ? est * price : null;
          add(checks, "Estimasi gas deploy", est ? "ok" : "warn", est ? `${est} gas (≈ ${ethers.formatEther(cost)} ETH pada harga gas saat ini)` : "tidak dapat diestimasi");
          if (bal === 0n) add(checks, "Saldo deployer", "fail", "0 ETH; ambil ETH testnet dari faucet resmi Sepolia");
          else if (cost && bal < cost) add(checks, "Saldo deployer", "fail", `${ethers.formatEther(bal)} ETH < estimasi biaya ${ethers.formatEther(cost)} ETH`);
          else add(checks, "Saldo deployer", "ok", `${ethers.formatEther(bal)} ETH`);
        }
      }
    } catch (e) {
      add(checks, "Koneksi RPC", "fail", `gagal membaca dari RPC (${e.code || e.name})`);
    }
  } else {
    add(checks, "Pemeriksaan online", "warn", "dilewati (mode offline). Jalankan dengan PREFLIGHT_ONLINE=1 --network sepolia untuk membaca chainId/saldo/estimasi gas (tanpa transaksi).");
  }
  return { ok: !checks.some((c) => c.status === "fail"), checks };
}

module.exports = { preflight, SEPOLIA_CHAIN_ID };
