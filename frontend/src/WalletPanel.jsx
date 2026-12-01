import { useState } from "react";
import { api } from "./api";
import { useAuth } from "./auth";
import { Notice } from "./components";
import { hasWallet, short, signMessage, ROLE_WALLETS, isExpectedRoleWallet } from "./wallet";
import { useWallet } from "./WalletContext";

// Menghubungkan wallet dengan membuktikan penguasaan alamat lewat tanda tangan pesan (tanpa private key).
export default function WalletPanel({ purpose }) {
  const { user, refresh } = useAuth();
  const { address: activeWalletAddress, isConnected } = useWallet();
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const expectedAddress = ROLE_WALLETS[user?.role];
  const connectedMatchesRole = !expectedAddress || (isConnected && isExpectedRoleWallet(user?.role, activeWalletAddress));

  const link = async () => {
    setBusy(true); setErr("");
    try {
      const { message } = await api("/api/auth/wallet/challenge", { method: "POST" });
      const { address, signature } = await signMessage(message);
      if (expectedAddress && address.toLowerCase() !== expectedAddress.toLowerCase()) {
        throw new Error(
          `Alamat MetaMask tidak sesuai untuk peran ${user.role === "curator" ? "Kurator" : "Kreator"}. Gunakan ${expectedAddress} (saat ini terhubung: ${address}).`
        );
      }
      await api("/api/auth/wallet/verify", { method: "POST", body: { address, signature } });
      await refresh();
    } catch (e) {
      setErr(e.message || "Gagal menghubungkan wallet.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="panel" data-testid="wallet-panel">
      <h3>Wallet</h3>
      {expectedAddress && (
        <p className="small muted" style={{ marginBottom: "0.5rem" }}>
          Alamat MetaMask wajib untuk {user.role === "curator" ? "Kurator" : "Kreator"}: <span className="mono">{expectedAddress}</span>
        </p>
      )}
      {expectedAddress && isConnected && !connectedMatchesRole && (
        <Notice kind="warn">
          MetaMask saat ini terhubung ke <span className="mono">{activeWalletAddress}</span>. Ganti akun di MetaMask ke <span className="mono">{expectedAddress}</span>.
        </Notice>
      )}
      {user.wallet_verified ? (
        <p>
          Terhubung dan terverifikasi: <span className="mono" data-testid="wallet-address">{user.wallet_address}</span> ({short(user.wallet_address)})
        </p>
      ) : (
        <>
          <p>{purpose}</p>
          {!hasWallet() && (
            <Notice kind="warn">Wallet tidak ditemukan di browser ini. Pasang MetaMask lalu muat ulang halaman.</Notice>
          )}
        </>
      )}

      <Notice kind="error">{err}</Notice>

      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
        <button className="btn ghost sm" onClick={link} disabled={busy}>
          {busy ? "Menghubungkan..." : (user.wallet_verified ? "Ganti atau verifikasi ulang wallet" : "Hubungkan dan verifikasi wallet")}
        </button>

      </div>

      <p className="hint" style={{ marginTop: "0.75rem" }}>
        Anda hanya menandatangani sebuah pesan untuk membuktikan alamat. Aplikasi tidak pernah meminta private key atau seed phrase.
      </p>
    </div>
  );
}
