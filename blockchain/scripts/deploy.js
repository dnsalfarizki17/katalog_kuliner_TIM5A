/**
 * Deploy KatalogKuliner dan tulis catatan deployment (alamat, chainId, ABI, tx receipt, gasUsed).
 *
 *   Lokal : npx hardhat node  (terminal lain)  ->  npx hardhat run scripts/deploy.js --network localhost
 *   Sepolia (HANYA setelah persetujuan eksplisit & wallet latihan): lihat BLOCKCHAIN_DOCUMENTATION.md
 *
 * Variabel opsional: CURATOR_ADDRESS (kurator awal), ADMIN_ADDRESS (default: deployer).
 */
const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

async function main() {
  const { ethers, network, artifacts } = hre;
  const [deployer] = await ethers.getSigners();
  if (!deployer) throw new Error("Tidak ada akun penanda tangan. Untuk Sepolia, atur DEPLOYER_PRIVATE_KEY (akun latihan) di .env.");

  const net = await ethers.provider.getNetwork();
  const chainId = Number(net.chainId);
  const isLocal = chainId === 31337;
  if (!isLocal && process.env.CONFIRM_REAL_NETWORK_DEPLOY !== "yes") {
    throw new Error(
      `Deploy ke chainId ${chainId} (jaringan publik) dibatalkan. Set CONFIRM_REAL_NETWORK_DEPLOY=yes setelah Anda memastikan akun latihan & saldo testnet.`
    );
  }

  const admin = process.env.ADMIN_ADDRESS || deployer.address;
  const curator = process.env.CURATOR_ADDRESS || deployer.address;

  console.log(`Network: ${network.name} (chainId ${chainId}) | deployer: ${deployer.address}`);
  const Factory = await ethers.getContractFactory("KatalogKuliner");
  const contract = await Factory.deploy(admin, curator);
  const tx = contract.deploymentTransaction();
  const receipt = await tx.wait();
  const address = await contract.getAddress();

  const artifact = await artifacts.readArtifact("KatalogKuliner");
  const record = {
    contract: "KatalogKuliner",
    network: network.name,
    chainId,
    address,
    admin,
    initialCurator: curator,
    deployer: deployer.address,
    deployTxHash: tx.hash,
    blockNumber: receipt.blockNumber,
    status: receipt.status === 1 ? "success" : "failed",
    gasUsed: receipt.gasUsed.toString(),
    deployedAt: new Date().toISOString(),
    note: isLocal ? "Deployment lokal (Hardhat) - BUKAN bukti Sepolia." : "Deployment jaringan publik.",
  };

  const dir = path.resolve(__dirname, "..", "deployments");
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, `${network.name}-${chainId}.json`);
  fs.writeFileSync(file, JSON.stringify({ ...record, abi: artifact.abi }, null, 2));
  // ABI terpisah agar mudah dipakai frontend/backend
  const abiDir = path.resolve(__dirname, "..", "abi");
  fs.mkdirSync(abiDir, { recursive: true });
  fs.writeFileSync(path.join(abiDir, "KatalogKuliner.json"), JSON.stringify(artifact.abi, null, 2));

  console.log(JSON.stringify(record, null, 2));
  console.log(`Tersimpan: ${file}`);
  const explorer = chainId === 11155111 ? "https://sepolia.etherscan.io" : "";
  console.log("\nLangkah berikutnya (isi pada .env backend; alamat kontrak bersifat publik):");
  console.log(`  CHAIN_ID=${chainId}\n  CHAIN_NAME=${isLocal ? "Hardhat Lokal" : "Sepolia"}\n  CONTRACT_ADDRESS=${address}`);
  if (explorer) console.log(`  EXPLORER_TX_URL=${explorer}/tx/\n  EXPLORER_ADDRESS_URL=${explorer}/address/\n  Tautan kontrak: ${explorer}/address/${address}`);
  console.log(`  Pastikan wallet kurator (${curator}) sama dengan wallet yang ditautkan akun kurator di aplikasi.`);
}

main().catch((e) => {
  console.error(e.message || e);
  process.exit(1);
});
