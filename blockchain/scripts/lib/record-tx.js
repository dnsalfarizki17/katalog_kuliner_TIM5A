/**
 * Mencatat bukti transaksi dari receipt (HANYA MEMBACA): chainId, status, blok, gasUsed, event, jenis (deploy/mint/transfer).
 * Dipakai untuk bukti proposal "catat gasUsed untuk mint dan transfer" pada jaringan lokal maupun Sepolia.
 */
const fs = require("fs");
const path = require("path");
const { ethers } = require("ethers");

const ABI_PATH = path.resolve(__dirname, "..", "..", "abi", "KatalogKuliner.json");

function loadAbi() {
  return JSON.parse(fs.readFileSync(ABI_PATH, "utf8"));
}

async function recordTx(provider, txHash, { abi = loadAbi(), explorerTxUrl = "" } = {}) {
  if (!/^0x[0-9a-fA-F]{64}$/.test(txHash || "")) throw new Error("Hash transaksi tidak valid.");
  const [rc, tx, net] = await Promise.all([provider.getTransactionReceipt(txHash), provider.getTransaction(txHash), provider.getNetwork()]);
  if (!rc || !tx) throw new Error("Transaksi tidak ditemukan atau belum dikonfirmasi pada jaringan ini; tidak ada yang dicatat.");
  const iface = new ethers.Interface(abi);
  const events = [];
  for (const log of rc.logs) {
    try {
      const p = iface.parseLog(log);
      if (p) events.push({ name: p.name, args: Object.fromEntries(p.fragment.inputs.map((i, k) => [i.name, String(p.args[k])])) });
    } catch { /* log milik kontrak lain */ }
  }
  let kind = "other";
  if (rc.contractAddress) kind = "deploy";
  else if (events.some((e) => e.name === "WorkMinted")) kind = "mint";
  else if (events.some((e) => e.name === "Transfer" && e.args.from !== ethers.ZeroAddress)) kind = "transfer";
  return {
    kind,
    chainId: Number(net.chainId),
    txHash,
    blockNumber: rc.blockNumber,
    status: rc.status === 1 ? "success" : "failed",
    from: rc.from,
    to: rc.to,
    contractAddress: rc.contractAddress,
    gasUsed: rc.gasUsed.toString(),
    effectiveGasPrice: rc.gasPrice?.toString() ?? null,
    events,
    explorerUrl: explorerTxUrl ? `${explorerTxUrl}${txHash}` : null,
    recordedAt: new Date().toISOString(),
  };
}

function appendEvidence(file, record) {
  const list = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : [];
  if (!list.some((r) => r.txHash === record.txHash)) list.push(record);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(list, null, 2));
  return list.length;
}

module.exports = { recordTx, appendEvidence };
