const { expect } = require("chai");
const { ethers } = require("hardhat");
const { loadFixture } = require("@nomicfoundation/hardhat-toolbox/network-helpers");

const URI = "ipfs://bafybeigdyrzt5sfp7udm7hu76uh7y26nf3efuylqabf3oclgtqy55fbzdi";

async function deploy() {
  const [admin, curator, creator, other, buyer] = await ethers.getSigners();
  const Factory = await ethers.getContractFactory("KatalogKuliner");
  const c = await Factory.deploy(admin.address, curator.address);
  await c.waitForDeployment();
  return { c, admin, curator, creator, other, buyer };
}

describe("KatalogKuliner (ERC-721)", () => {
  describe("deployment & role", () => {
    it("memberi role kurator awal dan admin; nama/simbol benar", async () => {
      const { c, admin, curator, other } = await loadFixture(deploy);
      const CURATOR = await c.CURATOR_ROLE();
      expect(await c.hasRole(CURATOR, curator.address)).to.equal(true);
      expect(await c.hasRole(await c.DEFAULT_ADMIN_ROLE(), admin.address)).to.equal(true);
      expect(await c.hasRole(CURATOR, other.address)).to.equal(false);
      expect(await c.name()).to.equal("Katalog Kuliner Lokal");
      expect(await c.symbol()).to.equal("KKL");
    });

    it("menolak admin alamat nol dan boleh tanpa kurator awal", async () => {
      const [admin] = await ethers.getSigners();
      const F = await ethers.getContractFactory("KatalogKuliner");
      await expect(F.deploy(ethers.ZeroAddress, admin.address)).to.be.revertedWith("admin: zero address");
      const c = await F.deploy(admin.address, ethers.ZeroAddress);
      expect(await c.hasRole(await c.CURATOR_ROLE(), admin.address)).to.equal(false);
    });

    it("admin dapat memberi dan mencabut role kurator", async () => {
      const { c, admin, other, creator } = await loadFixture(deploy);
      const CURATOR = await c.CURATOR_ROLE();
      await c.connect(admin).grantRole(CURATOR, other.address);
      await expect(c.connect(other).mint(creator.address, "FOOD-010", URI)).to.emit(c, "WorkMinted");
      await c.connect(admin).revokeRole(CURATOR, other.address);
      await expect(c.connect(other).mint(creator.address, "FOOD-011", URI)).to.be.revertedWithCustomError(
        c,
        "AccessControlUnauthorizedAccount"
      );
    });
  });

  describe("mint", () => {
    it("1. mint sah oleh kurator kepada alamat kreator", async () => {
      const { c, curator, creator } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      expect(await c.totalIssued()).to.equal(1n);
      expect(await c.balanceOf(creator.address)).to.equal(1n);
    });

    it("2. mint tanpa peran ditolak (dicek di kontrak) — termasuk kreator sendiri", async () => {
      const { c, creator, other } = await loadFixture(deploy);
      await expect(c.connect(other).mint(creator.address, "FOOD-001", URI)).to.be.revertedWithCustomError(
        c,
        "AccessControlUnauthorizedAccount"
      );
      await expect(c.connect(creator).mint(creator.address, "FOOD-001", URI)).to.be.revertedWithCustomError(
        c,
        "AccessControlUnauthorizedAccount"
      );
    });

    it("3. penerima tidak valid: alamat nol dan kontrak non-receiver ditolak", async () => {
      const { c, curator } = await loadFixture(deploy);
      await expect(c.connect(curator).mint(ethers.ZeroAddress, "FOOD-001", URI))
        .to.be.revertedWithCustomError(c, "InvalidCreator")
        .withArgs(ethers.ZeroAddress);
      // kontrak itu sendiri tidak mengimplementasikan IERC721Receiver -> _safeMint revert
      await expect(c.connect(curator).mint(await c.getAddress(), "FOOD-002", URI)).to.be.revertedWithCustomError(
        c,
        "ERC721InvalidReceiver"
      );
    });

    it("4. parameter tidak valid: workId kosong/terlalu panjang, URI kosong/terlalu panjang", async () => {
      const { c, curator, creator } = await loadFixture(deploy);
      await expect(c.connect(curator).mint(creator.address, "", URI)).to.be.revertedWithCustomError(c, "EmptyWorkId");
      await expect(c.connect(curator).mint(creator.address, "F".repeat(65), URI))
        .to.be.revertedWithCustomError(c, "WorkIdTooLong")
        .withArgs(65);
      await expect(c.connect(curator).mint(creator.address, "FOOD-001", "")).to.be.revertedWithCustomError(
        c,
        "EmptyTokenURI"
      );
      await expect(c.connect(curator).mint(creator.address, "FOOD-001", "i".repeat(513)))
        .to.be.revertedWithCustomError(c, "TokenURITooLong")
        .withArgs(513);
      // batas tepat diterima
      await c.connect(curator).mint(creator.address, "F".repeat(64), "i".repeat(512));
    });

    it("5. ID karya duplikat ditolak, walau setelah token ditransfer", async () => {
      const { c, curator, creator, buyer } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      await expect(c.connect(curator).mint(buyer.address, "FOOD-001", URI + "x"))
        .to.be.revertedWithCustomError(c, "WorkAlreadyIssued")
        .withArgs("FOOD-001", 1n);
      await c.connect(creator).transferFrom(creator.address, buyer.address, 1n);
      await expect(c.connect(curator).mint(creator.address, "FOOD-001", URI)).to.be.revertedWithCustomError(
        c,
        "WorkAlreadyIssued"
      );
    });
  });

  describe("pembacaan", () => {
    it("6. membaca metadata: tokenURI, getWork, tokenIdOfWork, isWorkIssued", async () => {
      const { c, curator, creator } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      expect(await c.tokenURI(1n)).to.equal(URI);
      const w = await c.getWork(1n);
      expect(w.workId).to.equal("FOOD-001");
      expect(w.creator).to.equal(creator.address);
      expect(w.currentOwner).to.equal(creator.address);
      expect(w.uri).to.equal(URI);
      expect(await c.tokenIdOfWork("FOOD-001")).to.equal(1n);
      expect(await c.isWorkIssued("FOOD-001")).to.equal(true);
      expect(await c.isWorkIssued("FOOD-404")).to.equal(false);
      expect(await c.tokenIdOfWork("FOOD-404")).to.equal(0n);
      await expect(c.getWork(99n)).to.be.revertedWithCustomError(c, "WorkNotFound").withArgs(99n);
      await expect(c.tokenURI(99n)).to.be.revertedWithCustomError(c, "ERC721NonexistentToken");
    });

    it("7. pemilik setelah mint = kreator (bukan kurator); token ID berurutan dari 1", async () => {
      const { c, curator, creator, other } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      await c.connect(curator).mint(other.address, "FOOD-002", URI + "2");
      expect(await c.ownerOf(1n)).to.equal(creator.address);
      expect(await c.ownerOf(2n)).to.equal(other.address);
      expect(await c.balanceOf(curator.address)).to.equal(0n);
    });

    it("mendukung interface ERC-165: ERC721, ERC721Metadata, AccessControl", async () => {
      const { c } = await loadFixture(deploy);
      expect(await c.supportsInterface("0x80ac58cd")).to.equal(true); // ERC721
      expect(await c.supportsInterface("0x5b5e139f")).to.equal(true); // Metadata
      expect(await c.supportsInterface("0x7965db0b")).to.equal(true); // AccessControl
      expect(await c.supportsInterface("0xffffffff")).to.equal(false);
    });
  });

  describe("transfer", () => {
    it("8. transfer sah oleh pemilik; ID karya & kreator asli tetap tercatat", async () => {
      const { c, curator, creator, buyer } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      await c.connect(creator).transferFrom(creator.address, buyer.address, 1n);
      expect(await c.ownerOf(1n)).to.equal(buyer.address);
      const w = await c.getWork(1n);
      expect(w.creator).to.equal(creator.address); // atribusi tetap
      expect(w.currentOwner).to.equal(buyer.address);
      expect(w.uri).to.equal(URI); // URI tidak berubah
    });

    it("9. transfer tanpa hak ditolak (bukan pemilik, bukan kurator, bukan admin)", async () => {
      const { c, admin, curator, creator, other, buyer } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      for (const s of [other, curator, admin]) {
        await expect(c.connect(s).transferFrom(creator.address, buyer.address, 1n)).to.be.revertedWithCustomError(
          c,
          "ERC721InsufficientApproval"
        );
      }
      expect(await c.ownerOf(1n)).to.equal(creator.address);
    });

    it("10. transfer ke alamat nol ditolak", async () => {
      const { c, curator, creator } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      await expect(
        c.connect(creator).transferFrom(creator.address, ethers.ZeroAddress, 1n)
      ).to.be.revertedWithCustomError(c, "ERC721InvalidReceiver");
    });

    it("approval berfungsi sesuai ERC-721 dan transfer oleh approved sah", async () => {
      const { c, curator, creator, other, buyer } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      await c.connect(creator).approve(other.address, 1n);
      await c.connect(other).transferFrom(creator.address, buyer.address, 1n);
      expect(await c.ownerOf(1n)).to.equal(buyer.address);
      expect(await c.getApproved(1n)).to.equal(ethers.ZeroAddress); // approval dihapus saat transfer
    });
  });

  describe("event & atomisitas", () => {
    it("11. event WorkMinted dan Transfer(0x0 -> kreator) benar", async () => {
      const { c, curator, creator } = await loadFixture(deploy);
      const hash = ethers.keccak256(ethers.toUtf8Bytes("FOOD-001"));
      await expect(c.connect(curator).mint(creator.address, "FOOD-001", URI))
        .to.emit(c, "WorkMinted")
        .withArgs(1n, hash, "FOOD-001", creator.address, curator.address, URI)
        .and.to.emit(c, "Transfer")
        .withArgs(ethers.ZeroAddress, creator.address, 1n);
    });

    it("event Transfer pada transfer sah", async () => {
      const { c, curator, creator, buyer } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      await expect(c.connect(creator).transferFrom(creator.address, buyer.address, 1n))
        .to.emit(c, "Transfer")
        .withArgs(creator.address, buyer.address, 1n);
    });

    it("12. revert tidak mengubah state (counter, mapping, saldo, token ID berikutnya)", async () => {
      const { c, curator, creator, other } = await loadFixture(deploy);
      await c.connect(curator).mint(creator.address, "FOOD-001", URI);
      const before = [await c.totalIssued(), await c.balanceOf(creator.address), await c.tokenIdOfWork("FOOD-002")];
      await expect(c.connect(other).mint(creator.address, "FOOD-002", URI)).to.be.reverted; // tanpa role
      await expect(c.connect(curator).mint(creator.address, "FOOD-001", URI)).to.be.reverted; // duplikat
      await expect(c.connect(curator).mint(ethers.ZeroAddress, "FOOD-002", URI)).to.be.reverted; // penerima
      const after = [await c.totalIssued(), await c.balanceOf(creator.address), await c.tokenIdOfWork("FOOD-002")];
      expect(after).to.deep.equal(before);
      // token ID berikutnya tetap 2 (tidak ada nomor terbuang)
      await c.connect(curator).mint(creator.address, "FOOD-002", URI + "2");
      expect(await c.tokenIdOfWork("FOOD-002")).to.equal(2n);
    });

    it("tidak ada fungsi untuk mengubah URI/ID setelah mint (immutabilitas)", async () => {
      const { c } = await loadFixture(deploy);
      const names = c.interface.fragments.filter((f) => f.type === "function").map((f) => f.name);
      expect(names.filter((n) => /^set|^update|^burn/i.test(n))).to.deep.equal(["setApprovalForAll"]);
    });

    it("gasUsed mint dan transfer tercatat (bukti untuk laporan)", async () => {
      const { c, curator, creator, buyer } = await loadFixture(deploy);
      const r1 = await (await c.connect(curator).mint(creator.address, "FOOD-001", URI)).wait();
      const r2 = await (await c.connect(creator).transferFrom(creator.address, buyer.address, 1n)).wait();
      expect(r1.gasUsed).to.be.greaterThan(0n);
      expect(r2.gasUsed).to.be.greaterThan(0n);
      console.log(`      [gas] mint=${r1.gasUsed} transfer=${r2.gasUsed} (jaringan hardhat lokal)`);
    });
  });
});
