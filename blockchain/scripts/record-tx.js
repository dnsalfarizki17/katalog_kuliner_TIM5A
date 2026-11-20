/**
 * Catat bukti satu transaksi (mint/transfer/deploy) ke deployments/evidence-<jaringan>-<chainId>.json. HANYA MEMBACA.
 *   TX_HASH=0x... npx hardhat run scripts/record-tx.js --network sepolia
 */
const path = require("path");
const hre = require("hardhat");
const { recordTx, appendEvidence } = require("./lib/record-tx");

async function main() {
  const rec = await recordTx(hre.ethers.provider, process.env.TX_HASH, { explorerTxUrl: process.env.EXPLORER_TX_URL || "" });
  const file = path.resolve(__dirname, "..", "deployments", `evidence-${hre.network.name}-${rec.chainId}.json`);
  const n = appendEvidence(file, rec);
  console.log(JSON.stringify(rec, null, 2));
  console.log(`Tersimpan (${n} catatan): ${file}`);
}
main().catch((e) => { console.error(e.message || e); process.exit(1); });
