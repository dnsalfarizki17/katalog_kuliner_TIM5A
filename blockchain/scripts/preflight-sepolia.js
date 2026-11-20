/**
 * Pemeriksaan kesiapan Sepolia. TIDAK mengirim transaksi, TIDAK men-deploy.
 *   Offline : npx hardhat run scripts/preflight-sepolia.js
 *   Online  : PREFLIGHT_ONLINE=1 npx hardhat run scripts/preflight-sepolia.js --network sepolia   (hanya panggilan baca RPC)
 */
const hre = require("hardhat");
const { preflight } = require("./lib/preflight");

async function main() {
  const online = process.env.PREFLIGHT_ONLINE === "1";
  if (online && hre.network.name !== "sepolia") throw new Error("Mode online memerlukan --network sepolia (dan SEPOLIA_RPC_URL).");
  const res = await preflight(process.env, { provider: online ? hre.ethers.provider : null });
  const icon = { ok: "OK  ", warn: "WARN", fail: "FAIL" };
  for (const c of res.checks) console.log(`[${icon[c.status]}] ${c.name}: ${c.detail}`);
  console.log(res.ok ? "\nHasil: tidak ada kegagalan. (Ini BUKAN deployment.)" : "\nHasil: ada pemeriksaan GAGAL; perbaiki sebelum deployment.");
  process.exit(res.ok ? 0 : 1);
}
main().catch((e) => { console.error(e.message || e); process.exit(1); });
