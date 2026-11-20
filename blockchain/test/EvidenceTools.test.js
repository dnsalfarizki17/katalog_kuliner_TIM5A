// Uji alat kesiapan/bukti (preflight + record-tx) pada jaringan Hardhat lokal. Alat ini hanya membaca; tidak ada jaringan publik.
const { expect } = require("chai");
const { ethers } = require("hardhat");
const { preflight } = require("../scripts/lib/preflight");
const { recordTx, appendEvidence } = require("../scripts/lib/record-tx");
const fs = require("fs");
const os = require("os");
const path = require("path");

async function setup() {
  const [admin, curator, creator, buyer] = await ethers.getSigners();
  const c = await (await ethers.getContractFactory("KatalogKuliner")).deploy(admin.address, curator.address);
  await c.waitForDeployment();
  return { c, admin, curator, creator, buyer };
}

describe("Alat bukti transaksi (record-tx)", () => {
  it("mencatat deploy, mint, dan transfer: jenis, gasUsed sama dengan receipt, event ter-decode", async () => {
    const { c, curator, creator, buyer } = await setup();
    const dep = await recordTx(ethers.provider, c.deploymentTransaction().hash);
    expect(dep.kind).to.equal("deploy");
    expect(dep.contractAddress).to.equal(await c.getAddress());

    const mintTx = await c.connect(curator).mint(creator.address, "FOOD-900", "ipfs://bafkreiuji");
    const mint = await recordTx(ethers.provider, mintTx.hash, { explorerTxUrl: "https://contoh.invalid/tx/" });
    const mintRc = await mintTx.wait();
    expect(mint.kind).to.equal("mint");
    expect(mint.gasUsed).to.equal(mintRc.gasUsed.toString());
    expect(mint.status).to.equal("success");
    expect(mint.chainId).to.equal(31337);
    expect(mint.events.map((e) => e.name)).to.include.members(["WorkMinted", "Transfer"]);
    expect(mint.explorerUrl).to.equal(`https://contoh.invalid/tx/${mintTx.hash}`);

    const trTx = await c.connect(creator).transferFrom(creator.address, buyer.address, 1);
    const tr = await recordTx(ethers.provider, trTx.hash);
    expect(tr.kind).to.equal("transfer");
    expect(tr.gasUsed).to.equal((await trTx.wait()).gasUsed.toString());
    expect(Number(tr.gasUsed)).to.be.lessThan(Number(mint.gasUsed));
  });

  it("menolak hash tidak valid dan transaksi yang tidak ada (tidak mencatat data palsu)", async () => {
    await expect(recordTx(ethers.provider, "0x123")).to.be.rejectedWith("tidak valid");
    await expect(recordTx(ethers.provider, "0x" + "ab".repeat(32))).to.be.rejectedWith("tidak ditemukan");
  });

  it("appendEvidence idempoten per txHash", () => {
    const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "ev-")), "e.json");
    expect(appendEvidence(f, { txHash: "0xa" })).to.equal(1);
    expect(appendEvidence(f, { txHash: "0xa" })).to.equal(1);
    expect(appendEvidence(f, { txHash: "0xb" })).to.equal(2);
  });
});

describe("Preflight Sepolia (baca saja)", () => {
  const goodEnv = () => ({
    SEPOLIA_RPC_URL: "https://rpc.contoh.invalid/v2/RAHASIA-API-KEY-12345",
    DEPLOYER_PRIVATE_KEY: ethers.Wallet.createRandom().privateKey, // dibangkitkan saat uji, bukan rahasia nyata
    CURATOR_ADDRESS: ethers.Wallet.createRandom().address,
    CHAIN_ID: "31337",
  });
  const by = (res, name) => res.checks.find((c) => c.name === name);

  it("konfigurasi kosong -> gagal pada RPC dan kunci, tanpa menyentuh jaringan", async () => {
    const r = await preflight({});
    expect(r.ok).to.equal(false);
    expect(by(r, "SEPOLIA_RPC_URL").status).to.equal("fail");
    expect(by(r, "DEPLOYER_PRIVATE_KEY").status).to.equal("fail");
    expect(by(r, "Pemeriksaan online").status).to.equal("warn");
  });

  it("konfigurasi sah -> lolos offline; kunci dan URL RPC lengkap TIDAK muncul pada keluaran", async () => {
    const env = goodEnv();
    const r = await preflight(env);
    const text = JSON.stringify(r);
    expect(r.ok).to.equal(true);
    expect(text).to.not.include(env.DEPLOYER_PRIVATE_KEY).and.not.include(env.DEPLOYER_PRIVATE_KEY.slice(2)).and.not.include("RAHASIA-API-KEY");
    expect(by(r, "DEPLOYER_PRIVATE_KEY").detail).to.include(new ethers.Wallet(env.DEPLOYER_PRIVATE_KEY).address);
    expect(by(r, "Ukuran kontrak").status).to.equal("ok");
    expect(by(r, "CHAIN_ID (backend)").status).to.equal("warn"); // masih lokal sampai deploy
  });

  it("menolak RPC http, kunci salah format, dan alamat kurator tidak valid", async () => {
    const r = await preflight({ ...goodEnv(), SEPOLIA_RPC_URL: "http://x.invalid", DEPLOYER_PRIVATE_KEY: "kata-kata seed phrase", CURATOR_ADDRESS: "0x123" });
    expect(by(r, "SEPOLIA_RPC_URL").detail).to.equal("harus https");
    expect(by(r, "DEPLOYER_PRIVATE_KEY").status).to.equal("fail");
    expect(JSON.stringify(r)).to.not.include("seed phrase");
    expect(by(r, "CURATOR_ADDRESS").status).to.equal("fail");
  });

  it("online: mendeteksi jaringan salah (RPC lokal 31337 vs diharapkan Sepolia)", async () => {
    const r = await preflight(goodEnv(), { provider: ethers.provider });
    expect(r.ok).to.equal(false);
    expect(by(r, "chainId RPC").detail).to.include("jaringan salah");
  });

  it("online: saldo nol -> gagal; saldo cukup -> lolos dengan estimasi gas > 0 (jaringan lokal sebagai pengganti)", async () => {
    const env = goodEnv();
    let r = await preflight(env, { provider: ethers.provider, expectedChainId: 31337 });
    expect(by(r, "Saldo deployer").status).to.equal("fail");
    const [funder] = await ethers.getSigners();
    const addr = new ethers.Wallet(env.DEPLOYER_PRIVATE_KEY).address;
    await (await funder.sendTransaction({ to: addr, value: ethers.parseEther("5") })).wait();
    r = await preflight(env, { provider: ethers.provider, expectedChainId: 31337 });
    expect(r.ok).to.equal(true);
    expect(by(r, "Saldo deployer").status).to.equal("ok");
    expect(Number(by(r, "Estimasi gas deploy").detail.split(" ")[0])).to.be.greaterThan(1000000);
  });
});
