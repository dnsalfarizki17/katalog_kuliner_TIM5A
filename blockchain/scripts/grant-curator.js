/**
 * Skrip untuk memberikan hak CURATOR_ROLE kepada akun kurator di Smart Contract yang sudah ter-deploy.
 * Jalankan:
 *   Lokal: cd blockchain && npx hardhat run scripts/grant-curator.js --network localhost
 *   Sepolia: cd blockchain && npx hardhat run scripts/grant-curator.js --network sepolia
 */
const path = require("path");
require("dotenv").config({ path: path.resolve(__dirname, "../../.env") });
const hre = require("hardhat");

async function main() {
  const { ethers, network } = hre;
  const [adminSigner] = await ethers.getSigners();

  const curatorAddress = process.env.CURATOR_ADDRESS || "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC";
  const contractAddress = process.env.CONTRACT_ADDRESS;

  if (!contractAddress) {
    throw new Error("CONTRACT_ADDRESS belum diisi di file .env");
  }

  console.log(`Jaringan        : ${network.name}`);
  console.log(`Admin Pengirim  : ${adminSigner.address}`);
  console.log(`Target Kurator  : ${curatorAddress}`);
  console.log(`Alamat Kontrak  : ${contractAddress}`);

  const contract = await ethers.getContractAt("KatalogKuliner", contractAddress, adminSigner);
  const CURATOR_ROLE = await contract.CURATOR_ROLE();

  const hasRoleBefore = await contract.hasRole(CURATOR_ROLE, curatorAddress);
  console.log(`Status Role Awal: ${hasRoleBefore ? "SUDAH AKTIF" : "BELUM AKTIF"}`);

  if (!hasRoleBefore) {
    console.log(`Mengirim transaksi grantRole(${CURATOR_ROLE}, ${curatorAddress})...`);
    const tx = await contract.grantRole(CURATOR_ROLE, curatorAddress);
    console.log(`Tx Hash: ${tx.hash}. Menunggu konfirmasi blok...`);
    const receipt = await tx.wait();
    console.log(`[SUKSES] CURATOR_ROLE berhasil diberikan di blok ${receipt.blockNumber}!`);
  } else {
    console.log(`[INFO] Alamat ${curatorAddress} sudah berstatus kurator resmi on-chain.`);
  }
}

main().catch((e) => {
  console.error(e.message || e);
  process.exit(1);
});
