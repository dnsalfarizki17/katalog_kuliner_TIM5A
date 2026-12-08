// Integrasi wallet (MetaMask / penyedia EIP-1193). Aplikasi TIDAK pernah meminta atau menyimpan private key/seed phrase.
// Semua interaksi blockchain menggunakan window.ethereum.request() langsung (EIP-1193)
// untuk menghindari bug ethers v6 "could not coalesce error" pada BrowserProvider/Contract.
import { Interface, getAddress, id } from "ethers";

export const MINT_ABI = [
  "function mint(address creator, string workId, string uri) returns (uint256)",
  "function CURATOR_ROLE() view returns (bytes32)",
  "function hasRole(bytes32 role, address account) view returns (bool)",
  "function getWork(uint256 tokenId) view returns (string workId, address creator, address currentOwner, string uri)",
  "function tokenIdOfWork(string workId) view returns (uint256)",
  "function isWorkIssued(string workId) view returns (bool)",
  "function totalIssued() view returns (uint256)",
  "function tokenURI(uint256 tokenId) view returns (string)",
  "function ownerOf(uint256 tokenId) view returns (address)",
];

// Interface ethers untuk ABI encoding saja (tidak butuh provider)
const iface = new Interface(MINT_ABI);
export const CURATOR_ROLE_HASH = "0x850d585eb7f024ccee5e68e55f2c26cc72e1e6ee456acf62135757a5eb9d4a10";

export const ROLE_WALLETS = {
  creator: null,
  curator: "0x015f8B68771F7D3Fd819749beD6dB49c82d47d57",
};

export function isExpectedRoleWallet(role, address) {
  const expected = ROLE_WALLETS[role];
  if (!expected) return true;
  if (!address) return false;
  return address.toLowerCase() === expected.toLowerCase();
}

export const NETWORKS = {
  31337: {
    chainId: "0x7a69",
    chainIdNumber: 31337,
    chainName: "Hardhat Local",
    nativeCurrency: { name: "Ether", symbol: "ETH", decimals: 18 },
    rpcUrls: ["http://127.0.0.1:8545"],
    blockExplorerUrls: null,
  },
  11155111: {
    chainId: "0xaa36a7",
    chainIdNumber: 11155111,
    chainName: "Sepolia Testnet",
    nativeCurrency: { name: "Sepolia Ether", symbol: "ETH", decimals: 18 },
    rpcUrls: [
      "https://ethereum-sepolia-rpc.publicnode.com",
      "https://rpc2.sepolia.org",
      "https://rpc.sepolia.org",
      "https://1rpc.io/sepolia",
    ],
    blockExplorerUrls: ["https://sepolia.etherscan.io"],
  },
};

export class WalletError extends Error {
  constructor(code, message, detail = null) {
    super(message);
    this.code = code;
    this.detail = detail;
  }
}

export const hasWallet = () => typeof window !== "undefined" && !!window.ethereum;

async function readChainId() {
  let hexChainId;
  try {
    hexChainId = await window.ethereum.request({ method: "eth_chainId" });
  } catch (e) {
    throw new WalletError("chain_unavailable", "Tidak dapat membaca jaringan aktif dari wallet MetaMask.", e);
  }
  if (typeof hexChainId !== "string" || !/^0x[0-9a-f]+$/i.test(hexChainId)) {
    throw new WalletError("chain_unavailable", "Wallet MetaMask mengembalikan chain ID yang tidak valid.");
  }
  const chainId = Number.parseInt(hexChainId, 16);
  if (!Number.isSafeInteger(chainId)) {
    throw new WalletError("chain_unavailable", "Wallet MetaMask mengembalikan chain ID yang tidak valid.");
  }
  return chainId;
}

export function mapError(e) {
  const msg = String(e?.shortMessage || e?.message || e?.data?.message || "");
  const code = e?.code || e?.info?.error?.code || e?.data?.code || e?.error?.code;

  if (
    code === "ACTION_REJECTED" ||
    code === 4001 ||
    msg.toLowerCase().includes("rejected") ||
    msg.toLowerCase().includes("denied") ||
    msg.toLowerCase().includes("user rejected")
  ) {
    return new WalletError("user_rejected", "Transaksi atau permintaan koneksi dibatalkan di MetaMask.");
  }
  if (code === 4100 || msg.toLowerCase().includes("not been authorized")) {
    return new WalletError("unauthorized", "Akun MetaMask belum diizinkan untuk situs ini. Buka ekstensi MetaMask, klik status 'Not connected' di pojok kiri atas, lalu pilih 'Connect'.");
  }
  if (code === -32002 || msg.toLowerCase().includes("already pending")) {
    return new WalletError("pending_request", "Permintaan koneksi MetaMask sedang terbuka. Silakan buka ekstensi MetaMask Anda.");
  }
  if (
    code === "INSUFFICIENT_FUNDS" ||
    msg.toLowerCase().includes("insufficient funds") ||
    msg.toLowerCase().includes("exceeds balance") ||
    msg.toLowerCase().includes("gas * price + value") ||
    msg.toLowerCase().includes("gas required exceeds allowance")
  ) {
    return new WalletError(
      "insufficient_funds",
      "Saldo SepoliaETH pada dompet Anda tidak mencukupi untuk membayar biaya gas transaksi. Silakan isi saldo melalui Sepolia Faucet (misalnya sepoliafaucet.com atau faucet.quicknode.com) lalu coba lagi."
    );
  }
  if (msg.includes("Nonce too high") || msg.includes("nonce is too low") || msg.toLowerCase().includes("nonce")) {
    return new WalletError(
      "nonce_desync",
      "Nomor urut transaksi (nonce) di MetaMask tidak sinkron dengan node blockchain. Buka MetaMask -> Settings -> Advanced -> klik 'Clear activity tab data' / 'Reset account', lalu ulangi transaksi."
    );
  }
  if (msg.includes("coalesce")) {
    // Ethers v6 internal coalesce error handling
    if (e?.info?.error?.code === 4001 || String(e?.info?.error?.message).includes("reject")) {
      return new WalletError("user_rejected", "Anda menolak permintaan tanda tangan di MetaMask.");
    }
    return new WalletError("wallet_error", "Koneksi MetaMask bermasalah. Pastikan ekstensi MetaMask aktif, buka dompet Anda, lalu coba lagi.");
  }
  if (e instanceof WalletError) return e;
  return new WalletError("other", msg || "Wallet gagal memproses permintaan.", e);
}

export function short(a) {
  if (!a) return "";
  try {
    const cs = getAddress(a);
    return `${cs.slice(0, 6)}…${cs.slice(-4)}`;
  } catch {
    return `${a.slice(0, 6)}…${a.slice(-4)}`;
  }
}

export async function connectWallet() {
  if (!hasWallet()) {
    throw new WalletError("no_wallet", "MetaMask tidak ditemukan. Pasang ekstensi MetaMask di browser lalu muat ulang halaman.");
  }
  try {
    const accounts = await window.ethereum.request({ method: "eth_requestAccounts" });
    if (!accounts || !accounts.length) {
      throw new WalletError("wallet_disconnected", "Tidak ada akun wallet yang dipilih di MetaMask.");
    }
    const address = getAddress(accounts[0]);
    const chainId = await readChainId();
    return { address, chainId };
  } catch (e) {
    throw mapError(e);
  }
}

export async function getActiveWallet() {
  if (!hasWallet()) return null;
  try {
    const accounts = await window.ethereum.request({ method: "eth_accounts" });
    if (!accounts || !accounts.length) return null;
    const address = getAddress(accounts[0]);
    const chainId = await readChainId();
    return { address, chainId };
  } catch (e) {
    throw mapError(e);
  }
}

export async function switchOrAddChain(targetChainId) {
  if (!hasWallet()) {
    throw new WalletError("no_wallet", "MetaMask tidak ditemukan.");
  }
  const hexChainId = "0x" + targetChainId.toString(16);
  try {
    await window.ethereum.request({
      method: "wallet_switchEthereumChain",
      params: [{ chainId: hexChainId }],
    });
  } catch (switchError) {
    const errCode = switchError?.code || switchError?.data?.originalError?.code || switchError?.info?.error?.code;
    const errMsg = String(switchError?.message || "");
    const isUnrecognized = errCode === 4902 || errMsg.includes("4902") || errMsg.toLowerCase().includes("unrecognized chain");

    if (isUnrecognized && NETWORKS[targetChainId]) {
      const net = NETWORKS[targetChainId];
      try {
        await window.ethereum.request({
          method: "wallet_addEthereumChain",
          params: [
            {
              chainId: hexChainId,
              chainName: net.chainName,
              nativeCurrency: net.nativeCurrency,
              rpcUrls: net.rpcUrls,
              blockExplorerUrls: net.blockExplorerUrls,
            },
          ],
        });
        await window.ethereum.request({
          method: "wallet_switchEthereumChain",
          params: [{ chainId: hexChainId }],
        });
      } catch (addError) {
        throw mapError(addError);
      }
    } else {
      throw mapError(switchError);
    }
  }
  const activeChainId = await readChainId();
  if (activeChainId !== targetChainId) {
    throw new WalletError(
      "wrong_network",
      `Wallet masih berada di chainId ${activeChainId}; diperlukan ${targetChainId}.`
    );
  }
}

export async function signMessage(message) {
  if (!hasWallet()) {
    throw new WalletError("no_wallet", "MetaMask tidak ditemukan. Pasang ekstensi MetaMask di browser lalu muat ulang halaman.");
  }

  // 1. Dapatkan akun MetaMask yang aktif
  let accounts;
  try {
    accounts = await window.ethereum.request({ method: "eth_requestAccounts" });
  } catch (e) {
    if (e?.code === 4001) {
      throw new WalletError("user_rejected", "Anda membatalkan permintaan koneksi akun di MetaMask.");
    }
    if (e?.code === -32002) {
      throw new WalletError("pending_request", "Permintaan koneksi MetaMask sedang terbuka. Silakan buka ikon ekstensi MetaMask Anda.");
    }
    throw mapError(e);
  }

  if (!accounts || !accounts.length) {
    throw new WalletError("wallet_disconnected", "Tidak ada akun MetaMask yang dipilih.");
  }

  const address = getAddress(accounts[0]);

  // 2. Format pesan ke hex UTF-8 (standar EIP-191 personal_sign)
  const hexMessage = "0x" + Array.from(new TextEncoder().encode(message))
    .map(b => b.toString(16).padStart(2, "0"))
    .join("");

  // 3. Panggil personal_sign langsung ke window.ethereum
  try {
    const signature = await window.ethereum.request({
      method: "personal_sign",
      params: [hexMessage, address.toLowerCase()],
    });
    return { address, signature };
  } catch (e) {
    if (e?.code === 4001 || String(e?.message).includes("rejected") || String(e?.message).includes("denied")) {
      throw new WalletError("user_rejected", "Anda menolak permintaan tanda tangan di MetaMask.");
    }
    // Jika akun belum diberi izin koneksi ke situs (Error 4100 unauthorized), minta ulang izin secara interaktif
    if (e?.code === 4100 || String(e?.message).includes("authorized")) {
      try {
        await window.ethereum.request({
          method: "wallet_requestPermissions",
          params: [{ eth_accounts: {} }],
        });
        const freshAccounts = await window.ethereum.request({ method: "eth_accounts" });
        if (freshAccounts?.length) {
          const freshAddr = getAddress(freshAccounts[0]);
          const retrySig = await window.ethereum.request({
            method: "personal_sign",
            params: [hexMessage, freshAddr.toLowerCase()],
          });
          return { address: freshAddr, signature: retrySig };
        }
      } catch {
        throw new WalletError("unauthorized", "Akun MetaMask belum terhubung ke localhost:5173. Buka MetaMask, klik tulisan 'Not connected' di pojok kiri atas, lalu klik 'Connect'.");
      }
    }
    // Fallback format jika wallet mengharapkan urutan parameter [address, message]
    try {
      const signature = await window.ethereum.request({
        method: "personal_sign",
        params: [address.toLowerCase(), hexMessage],
      });
      return { address, signature };
    } catch (e2) {
      if (e2?.code === 4001) {
        throw new WalletError("user_rejected", "Anda menolak permintaan tanda tangan di MetaMask.");
      }
      throw mapError(e2);
    }
  }
}

export async function ensureChain(expectedChainId) {
  const { address, chainId } = await connectWallet();
  if (chainId === expectedChainId) return { address };
  await switchOrAddChain(expectedChainId);
  return { address };
}

async function ensureContractDeployed(contractAddress) {
  const code = await window.ethereum.request({
    method: "eth_getCode",
    params: [contractAddress, "latest"],
  });
  if (!code || code === "0x" || code === "0x0") {
    throw new WalletError(
      "contract_not_deployed",
      `Smart Contract ${short(contractAddress)} tidak ditemukan pada jaringan MetaMask yang aktif. Pastikan server backend sudah di-restart dengan CONTRACT_ADDRESS terbaru dan MetaMask berada di jaringan yang benar.`
    );
  }
}

async function readCuratorRole(contractAddress, accountAddress) {
  await ensureContractDeployed(contractAddress);

  let role = CURATOR_ROLE_HASH;
  try {
    const roleResult = await window.ethereum.request({
      method: "eth_call",
      params: [{ to: contractAddress, data: iface.encodeFunctionData("CURATOR_ROLE") }, "latest"],
    });
    if (roleResult && roleResult !== "0x") {
      const [decodedRole] = iface.decodeFunctionResult("CURATOR_ROLE", roleResult);
      if (decodedRole) role = decodedRole;
    }
  } catch {
    // Fallback ke CURATOR_ROLE_HASH standar bila kontrak tidak mengekspos getter
  }

  const result = await window.ethereum.request({
    method: "eth_call",
    params: [{ to: contractAddress, data: iface.encodeFunctionData("hasRole", [role, accountAddress]) }, "latest"],
  });
  if (!result || result === "0x") {
    throw new WalletError(
      "contract_call_failed",
      `Kontrak ${short(contractAddress)} mengembalikan data kosong untuk hasRole(). Pastikan alamat kontrak dan jaringan MetaMask sudah sinkron.`
    );
  }
  const [hasCuratorRole] = iface.decodeFunctionResult("hasRole", result);
  return Boolean(hasCuratorRole);
}

export async function checkCuratorRole(contractAddress, accountAddress) {
  if (!contractAddress || !accountAddress) return false;
  try {
    return await readCuratorRole(contractAddress, accountAddress);
  } catch (e) {
    console.warn("Gagal membaca CURATOR_ROLE dari contract:", e);
    return false;
  }
}

function extractRevertData(err) {
  const candidates = [
    err?.data,
    err?.data?.data,
    err?.data?.originalError?.data,
    err?.error?.data,
    err?.info?.error?.data,
  ];
  for (const cand of candidates) {
    if (typeof cand === "string" && cand.startsWith("0x") && cand.length >= 10) {
      return cand.toLowerCase();
    }
  }
  const msg = String(err?.message || "");
  const m = msg.match(/0x[0-9a-fA-F]{8,}/);
  return m ? m[0].toLowerCase() : null;
}

function decodeMintRevertError(err, creator, workId) {
  const hex = extractRevertData(err);
  const selector = hex ? hex.slice(0, 10) : "";
  if (selector === "0x64a0ae92") {
    return `Alamat wallet kreator (${creator}) ditolak kontrak (ERC721InvalidReceiver): alamat memiliki kode kontrak/EIP-7702 yang tidak mendukung onERC721Received. Gunakan alamat EOA MetaMask pribadi yang bersih untuk kreator.`;
  }
  if (selector === "0xe2517d3f") {
    return "Wallet penanda tangan tidak memiliki CURATOR_ROLE di Smart Contract.";
  }
  const known = {
    [id("InvalidCreator(address)").slice(0, 10)]: `Alamat kreator (${creator}) tidak valid (address(0)).`,
    [id("EmptyWorkId()").slice(0, 10)]: "ID karya (workId) tidak boleh kosong.",
    [id("WorkIdTooLong(uint256)").slice(0, 10)]: `ID karya '${workId}' melebihi batas 64 byte.`,
    [id("EmptyTokenURI()").slice(0, 10)]: "tokenURI tidak boleh kosong.",
    [id("TokenURITooLong(uint256)").slice(0, 10)]: "tokenURI melebihi batas 512 byte.",
    [id("WorkAlreadyIssued(string,uint256)").slice(0, 10)]: `ID karya '${workId}' sudah pernah diterbitkan on-chain.`,
  };
  if (selector && known[selector]) {
    return known[selector];
  }
  return `Simulasi transaksi mint() gagal (akan revert di blockchain): ${err?.shortMessage || err?.message || "alasan tidak diketahui"}`;
}

// Mengirim transaksi mint. Penandatanganan dilakukan wallet kurator; backend tidak pernah menandatangani.
// Menggunakan window.ethereum.request() langsung untuk menghindari bug ethers v6 coalesce.
export async function sendMint({ contractAddress, chainId, expectedSigner, creator, workId, tokenUri }) {
  let normalizedContract;
  let normalizedCreator;
  try {
    normalizedContract = getAddress(contractAddress);
  } catch {
    throw new WalletError("invalid_params", "Alamat Smart Contract tidak valid.");
  }
  try {
    normalizedCreator = getAddress(creator);
  } catch {
    throw new WalletError("invalid_params", "Alamat wallet kreator penerima NFT tidak valid.");
  }
  if (/^0x0+$/i.test(normalizedCreator)) {
    throw new WalletError("invalid_params", "Alamat wallet kreator tidak boleh address(0).");
  }
  const utf8 = new TextEncoder();
  const trimmedWorkId = String(workId || "").trim();
  const trimmedUri = String(tokenUri || "").trim();
  if (!trimmedWorkId || utf8.encode(trimmedWorkId).length > 64) {
    throw new WalletError("invalid_params", "workId tidak boleh kosong atau melebihi 64 byte.");
  }
  if (!trimmedUri || utf8.encode(trimmedUri).length > 512) {
    throw new WalletError("invalid_params", "tokenURI tidak boleh kosong atau melebihi 512 byte.");
  }

  const { address } = await ensureChain(chainId);
  if (expectedSigner && address.toLowerCase() !== expectedSigner.toLowerCase()) {
    throw new WalletError(
      "wrong_account",
      `Akun wallet aktif (${short(address)}) bukan wallet kurator terverifikasi (${short(expectedSigner)}).`
    );
  }
  try {
    if (!(await readCuratorRole(normalizedContract, address))) {
      throw new WalletError(
        "unauthorized_curator",
        `Akun wallet ${short(address)} tidak memiliki CURATOR_ROLE di Smart Contract ${short(normalizedContract)}.`
      );
    }
    const activeChainId = await readChainId();
    if (activeChainId !== chainId) {
      throw new WalletError("wrong_network", `Wallet berpindah ke chainId ${activeChainId}; diperlukan ${chainId}.`);
    }
    const activeAccounts = await window.ethereum.request({ method: "eth_accounts" });
    if (!activeAccounts?.length) {
      throw new WalletError("wallet_disconnected", "Wallet terputus sebelum transaksi mint dikirim.");
    }
    if (getAddress(activeAccounts[0]) !== address) {
      throw new WalletError("wrong_account", "Akun MetaMask berubah sebelum transaksi mint dikirim.");
    }

    // Encode data mint(creator, workId, tokenUri)
    const mintData = iface.encodeFunctionData("mint", [normalizedCreator, trimmedWorkId, trimmedUri]);

    // Simulasi static eth_call sebelum popup MetaMask agar revert terdeteksi tanpa membuang gas SepoliaETH
    try {
      await window.ethereum.request({
        method: "eth_call",
        params: [{ from: address, to: normalizedContract, data: mintData }, "latest"],
      });
    } catch (simErr) {
      throw new WalletError("mint_simulation_reverted", decodeMintRevertError(simErr, normalizedCreator, trimmedWorkId), simErr);
    }

    const txParams = {
      from: address,
      to: normalizedContract,
      data: mintData,
    };

    // Khusus untuk Hardhat lokal (31337) saat node baru saja di-restart,
    // sinkronkan nonce jika diperlukan. Untuk jaringan publik/Sepolia (11155111),
    // jangan tetapkan nonce manual agar MetaMask mengelola nonce & antrean secara aman tanpa collision.
    if (chainId === 31337) {
      try {
        const nonceHex = await window.ethereum.request({
          method: "eth_getTransactionCount",
          params: [address, "latest"],
        });
        if (nonceHex !== undefined && nonceHex !== null) {
          txParams.nonce = nonceHex;
        }
      } catch (nonceErr) {
        console.warn("Gagal membaca on-chain nonce lokal:", nonceErr);
      }
    }

    // Kirim transaksi langsung via EIP-1193
    const txHash = await window.ethereum.request({
      method: "eth_sendTransaction",
      params: [txParams],
    });

    return txHash;
  } catch (e) {
    throw mapError(e);
  }
}

export function getExplorerTxUrl(chainId, txHash) {
  if (!txHash) return null;
  if (chainId === 11155111) return `https://sepolia.etherscan.io/tx/${txHash}`;
  return null;
}

export function getExplorerAddressUrl(chainId, address) {
  if (!address) return null;
  if (chainId === 11155111) return `https://sepolia.etherscan.io/address/${address}`;
  return null;
}

export async function waitForReceipt(txHash, { timeoutMs = 45000, intervalMs = 2000 } = {}) {
  if (!hasWallet() || !txHash) return null;
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const receipt = await window.ethereum.request({
        method: "eth_getTransactionReceipt",
        params: [txHash],
      });
      if (receipt) return receipt;
    } catch {
      // Abaikan error sementara saat polling receipt
    }
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
  return null;
}

export async function watchAssetInWallet({
  contractAddress,
  tokenId,
}) {
  if (!hasWallet() || !contractAddress || tokenId == null) return false;
  try {
    const wasAdded = await window.ethereum.request({
      method: "wallet_watchAsset",
      params: {
        type: "ERC721",
        options: {
          address: contractAddress,
          tokenId: String(tokenId),
        },
      },
    });
    return Boolean(wasAdded);
  } catch (err) {
    console.warn("MetaMask tidak dapat menambahkan NFT ke daftar aset:", err);
    return false;
  }
}
