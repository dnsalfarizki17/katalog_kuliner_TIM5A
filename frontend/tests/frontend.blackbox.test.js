import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { build } from "esbuild";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";

const ROOT = path.resolve(import.meta.dirname, "..");
const TMP_DIR = path.join(ROOT, ".tmp-blackbox-test");

let mod;
let originalWindow;
let originalFetch;
let originalConsoleError;

const SAMPLE_DISH = {
  work_id: "FOOD-001",
  id: 1,
  name: "Nasi Kuning Samarinda",
  category: { slug: "nasi-kuning-samarinda", name: "Nasi Kuning Samarinda", is_provisional: false },
  origin_region: "Samarinda, Kalimantan Timur",
  status: "published",
  status_label: "Diterbitkan on-chain",
  is_demo: false,
  image_url: "/api/images/1",
  token_id: 1,
  story: "Hidangan nasi kuning khas Samarinda dimasak dengan santan dan kunyit segar.",
  story_excerpt: "Hidangan nasi kuning khas Samarinda dimasak dengan santan...",
  source_summary: "Buku Kuliner Tradisional Nusantara (Kemendikbud)",
  license: { code: "CC-BY-4.0", name: "Creative Commons Atribusi 4.0" },
  owner_address: "0x015f8B68771F7D3Fd819749beD6dB49c82d47d57",
  contract_address: "0x720DE430dDE61D83feDb5b7E1c9c1E4faBAF5138",
  chain_id: 11155111,
  mint_tx_hash: "0x47d953e5e63cc92395576e724115e583a7de5fa9aca9611058fdb48867e1d9ba",
  token_uri: "ipfs://bafkreidvx6wn5k5wvcbv7ut5ams6myadaor4pf6gwdqnwpdpmhopmhphae",
  minted_at: "2026-12-03T11:49:26.527623",
};

before(async () => {
  originalWindow = globalThis.window;
  originalFetch = globalThis.fetch;
  originalConsoleError = console.error;
  console.error = (...args) => {
    const first = String(args[0] || "");
    if (first.includes("useLayoutEffect does nothing on the server")) return;
    originalConsoleError(...args);
  };
  fs.mkdirSync(TMP_DIR, { recursive: true });
  const entry = path.join(TMP_DIR, "bundle-entry.jsx");
  const outfile = path.join(TMP_DIR, "bundle.mjs");
  fs.writeFileSync(
    entry,
    `
    export * as authMod from "../src/auth.jsx";
    export * as walletCtxMod from "../src/WalletContext.jsx";
    export * as walletMod from "../src/wallet.js";
    export * as apiMod from "../src/api.js";
    export { DishCard, NFTDetailModal, PredictionResult, ProvenanceChain } from "../src/components.jsx";
    export { default as Gallery } from "../src/pages/Gallery.jsx";
    export { default as DishEditor } from "../src/pages/DishEditor.jsx";
    export { default as App } from "../src/App.jsx";
    export { default as WalletPanel } from "../src/WalletPanel.jsx";
    `,
    "utf8"
  );
  await build({
    entryPoints: [entry],
    bundle: true,
    platform: "node",
    format: "esm",
    outfile,
    jsx: "automatic",
    packages: "external",
    loader: { ".js": "jsx", ".jsx": "jsx" },
  });
  mod = await import(pathToFileURL(outfile).href);
});

after(() => {
  console.error = originalConsoleError;
  if (originalWindow === undefined) delete globalThis.window;
  else globalThis.window = originalWindow;
  if (originalFetch === undefined) delete globalThis.fetch;
  else globalThis.fetch = originalFetch;
  fs.rmSync(TMP_DIR, { recursive: true, force: true });
});

function renderWithProviders(element, { route = "/", authState = { user: null, ready: true } } = {}) {
  const originalUseAuth = mod.authMod.useAuth;
  return renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      { initialEntries: [route] },
      React.createElement(
        mod.authMod.AuthProvider,
        null,
        React.createElement(
          mod.walletCtxMod.WalletProvider,
          null,
          (() => {
            assert.equal(typeof originalUseAuth, "function");
            assert.ok(authState);
            return element;
          })()
        )
      )
    )
  );
}

test("1. Galeri publik: DishCard menampilkan karya terbit (#TokenID, Work ID, Kategori, Pemilik, Lisensi)", () => {
  const html = renderWithProviders(React.createElement(mod.DishCard, { d: SAMPLE_DISH, onQuickView: () => {} }));
  assert.match(html, /Nasi Kuning Samarinda/);
  assert.match(html, /FOOD-001/);
  assert.match(html, /#1/);
  assert.match(html, /Diterbitkan/);
  assert.match(html, /CC-BY-4\.0/);
  assert.match(html, /0x015f…7d57/);
});

test("2. Filter pencarian: Halaman Galeri merender input pencarian kata kunci & membaca parameter URL filter", () => {
  const html = renderWithProviders(React.createElement(mod.Gallery), {
    route: "/galeri?q=amplang&kategori=amplang-samarinda",
  });
  assert.match(html, /Galeri kuliner/);
  assert.match(html, /id="cari"/);
  assert.match(html, /value="amplang"/);
  assert.match(html, /Semua/);
});

test("3. Modal detail NFT: NFTDetailModal menampilkan dialog metadata ERC-721, Token URI, dan Mint Tx Hash", () => {
  const html = renderWithProviders(
    React.createElement(mod.NFTDetailModal, { dish: SAMPLE_DISH, onClose: () => {} })
  );
  assert.match(html, /role="dialog"/);
  assert.match(html, /Token #1/);
  assert.match(html, /Work ID:.*FOOD-001/);
  assert.match(html, /0x015f8B68771F7D3Fd819749beD6dB49c82d47d57/);
  assert.match(html, /ipfs:\/\/bafkreidvx6wn5k5wvcbv7ut5ams6myadaor4pf6gwdqnwpdpmhopmhphae/);
  assert.match(html, /0x47d953e5e63cc92395576e724115e583a7de5fa9aca9611058fdb48867e1d9ba/);
  assert.match(html, /\/verifikasi\/FOOD-001/);
});

test("4. Informasi perbandingan AI: PredictionResult menampilkan hasil klasifikasi, atribut sensorik, dan skor 3 kelas", () => {
  const prediction = {
    predicted_slug: "nasi-kuning-samarinda",
    confidence: 0.9465,
    status: "recognized",
    probabilities: {
      "nasi-kuning-samarinda": 0.9465,
      "ayam-cincane": 0.032,
      "amplang-samarinda": 0.0215,
    },
    analysis: {
      is_food: true,
      food_name: "Nasi Kuning Samarinda",
      description: "Nasi kuning berbumbu kunyit dan santan khas Samarinda.",
      estimated_calories: "520 kkal",
      sensory_tags: ["kunyit", "santan", "bumbu-habang"],
    },
  };
  const categories = {
    "nasi-kuning-samarinda": "Nasi Kuning Samarinda",
    "ayam-cincane": "Ayam Cincane",
    "amplang-samarinda": "Amplang Samarinda",
  };
  const html = renderToStaticMarkup(React.createElement(mod.PredictionResult, { prediction, categories }));
  assert.match(html, /Nasi Kuning Samarinda/);
  assert.match(html, /#kunyit/);
  assert.match(html, /Nasi Kuning Samarinda: 95%/);
  assert.match(html, /Ayam Cincane: 3%/);
  assert.match(html, /Amplang Samarinda: 2%/);
});

test("5. Proteksi halaman kurator: RequireRole memblokir pengunjung/anonim pada rute /kurator", () => {
  const anonHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      { initialEntries: ["/kurator"] },
      React.createElement(
        mod.authMod.AuthProvider,
        null,
        React.createElement(mod.walletCtxMod.WalletProvider, null, React.createElement(mod.App))
      )
    )
  );
  assert.doesNotMatch(anonHtml, /Daftar karya untuk dikurasi/i);
  assert.match(anonHtml, /Memuat sesi|Masuk/);
});

test("6. Validasi form kirim karya & parameter mint: DishEditor memaksa alur draf lengkap & sendMint menolak parameter tidak valid", async () => {
  const editorHtml = renderWithProviders(React.createElement(mod.DishEditor));
  assert.match(editorHtml, /Rujukan sumber 1/);
  assert.match(editorHtml, /Lisensi \/ izin penggunaan/);
  assert.match(editorHtml, /Simpan dan lanjut unggah foto/);
  assert.match(editorHtml, /Simpan draf terlebih dahulu untuk membuka unggah foto, klasifikasi AI, dan draf cerita\./);

  await assert.rejects(
    mod.walletMod.sendMint({
      contractAddress: "0x720DE430dDE61D83feDb5b7E1c9c1E4faBAF5138",
      chainId: 11155111,
      creator: "0x0000000000000000000000000000000000000000",
      workId: "FOOD-001",
      tokenUri: "ipfs://bafkreitest",
    }),
    (err) => err.code === "invalid_params"
  );
  await assert.rejects(
    mod.walletMod.sendMint({
      contractAddress: "0x720DE430dDE61D83feDb5b7E1c9c1E4faBAF5138",
      chainId: 11155111,
      creator: "0x015f8B68771F7D3Fd819749beD6dB49c82d47d57",
      workId: "",
      tokenUri: "ipfs://bafkreitest",
    }),
    (err) => err.code === "invalid_params"
  );
});

test("7. Koneksi wallet & otorisasi kurator: connectWallet dan checkCuratorRole membaca akun & peran Sepolia dengan benar", async () => {
  const curatorAddr = "0x015f8B68771F7D3Fd819749beD6dB49c82d47d57";
  const contractAddr = "0x720DE430dDE61D83feDb5b7E1c9c1E4faBAF5138";
  const { Interface } = await import("ethers");
  const iface = new Interface([
    "function CURATOR_ROLE() view returns (bytes32)",
    "function hasRole(bytes32 role, address account) view returns (bool)",
  ]);

  globalThis.window = {
    ethereum: {
      request: async ({ method, params }) => {
        if (method === "eth_requestAccounts") return [curatorAddr];
        if (method === "eth_chainId") return "0xaa36a7";
        if (method === "eth_getCode") return "0x60806040";
        if (method === "eth_call" && params[0].data === iface.encodeFunctionData("CURATOR_ROLE")) {
          return iface.encodeFunctionResult("CURATOR_ROLE", [mod.walletMod.CURATOR_ROLE_HASH]);
        }
        if (method === "eth_call") {
          return iface.encodeFunctionResult("hasRole", [true]);
        }
        throw new Error(`Unexpected request: ${method}`);
      },
    },
  };

  const connected = await mod.walletMod.connectWallet();
  assert.equal(connected.address, curatorAddr);
  assert.equal(connected.chainId, 11155111);
  const isCurator = await mod.walletMod.checkCuratorRole(contractAddr, connected.address);
  assert.equal(isCurator, true);
  assert.equal(mod.walletMod.isExpectedRoleWallet("curator", connected.address), true);
});
