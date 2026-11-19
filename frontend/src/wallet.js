// Integrasi wallet (MetaMask / penyedia EIP-1193). Aplikasi TIDAK pernah meminta atau menyimpan private key/seed phrase.
import { BrowserProvider, Contract } from "ethers";

export const MINT_ABI = ["function mint(address creator, string workId, string uri) returns (uint256)"];

export class WalletError extends Error {
  constructor(code, message) { super(message); this.code = code; }
}

export const hasWallet = () => typeof window !== "undefined" && !!window.ethereum;

function mapError(e) {
  if (e?.code === "ACTION_REJECTED" || e?.code === 4001 || e?.info?.error?.code === 4001) return new WalletError("user_rejected", "Anda menolak permintaan di wallet.");
  if (e instanceof WalletError) return e;
  return new WalletError("other", e?.shortMessage || e?.message || "Wallet gagal memproses permintaan.");
}

export async function connectWallet() {
  if (!hasWallet()) throw new WalletError("no_wallet", "Wallet tidak ditemukan. Pasang MetaMask lalu muat ulang halaman.");
  try {
    const provider = new BrowserProvider(window.ethereum);
    const accounts = await provider.send("eth_requestAccounts", []);
    if (!accounts?.length) throw new WalletError("wallet_disconnected", "Tidak ada akun wallet yang terhubung.");
    const net = await provider.getNetwork();
    return { provider, address: accounts[0], chainId: Number(net.chainId) };
  } catch (e) { throw mapError(e); }
}

export async function signMessage(message) {
  const { provider, address } = await connectWallet();
  try { const signer = await provider.getSigner(address); return { address, signature: await signer.signMessage(message) }; }
  catch (e) { throw mapError(e); }
}

export async function ensureChain(expectedChainId) {
  const { provider, address, chainId } = await connectWallet();
  if (chainId === expectedChainId) return { provider, address };
  try {
    await window.ethereum.request({ method: "wallet_switchEthereumChain", params: [{ chainId: "0x" + expectedChainId.toString(16) }] });
  } catch {
    throw new WalletError("wrong_network", `Wallet berada di jaringan chainId ${chainId}; pindah ke chainId ${expectedChainId} lalu ulangi.`);
  }
  const p2 = new BrowserProvider(window.ethereum);
  const n2 = Number((await p2.getNetwork()).chainId);
  if (n2 !== expectedChainId) throw new WalletError("wrong_network", `Jaringan wallet masih chainId ${n2}; diperlukan ${expectedChainId}.`);
  return { provider: p2, address };
}

// Mengirim transaksi mint. Penandatanganan dilakukan wallet kurator; backend tidak pernah menandatangani.
export async function sendMint({ contractAddress, chainId, expectedSigner, creator, workId, tokenUri }) {
  const { provider, address } = await ensureChain(chainId);
  if (expectedSigner && address.toLowerCase() !== expectedSigner.toLowerCase())
    throw new WalletError("wrong_account", `Akun wallet aktif (${short(address)}) bukan wallet kurator terverifikasi (${short(expectedSigner)}).`);
  try {
    const signer = await provider.getSigner(address);
    const c = new Contract(contractAddress, MINT_ABI, signer);
    const tx = await c.mint(creator, workId, tokenUri);
    return tx.hash;
  } catch (e) { throw mapError(e); }
}

export const short = (a) => (a ? `${a.slice(0, 6)}…${a.slice(-4)}` : "");
