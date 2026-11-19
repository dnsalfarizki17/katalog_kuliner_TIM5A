import { useState } from "react";
import { api } from "./api";
import { useAuth } from "./auth";
import { Notice } from "./components";
import { hasWallet, short, signMessage } from "./wallet";

// Menghubungkan wallet dengan membuktikan penguasaan alamat lewat tanda tangan pesan (tanpa private key).
export default function WalletPanel({ purpose }) {
  const { user, refresh } = useAuth();
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const link = async () => {
    setBusy(true); setErr("");
    try {
      const { message } = await api("/api/auth/wallet/challenge", { method: "POST" });
      const { address, signature } = await signMessage(message);
      await api("/api/auth/wallet/verify", { method: "POST", body: { address, signature } });
      await refresh();
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="panel" data-testid="wallet-panel">
      <h3>Wallet</h3>
      {user.wallet_verified ? (
        <p>Terhubung dan terverifikasi: <span className="mono" data-testid="wallet-address">{user.wallet_address}</span> ({short(user.wallet_address)})</p>
      ) : (
        <>
          <p>{purpose}</p>
          {!hasWallet() && <Notice kind="warn">Wallet tidak ditemukan di browser ini. Pasang MetaMask lalu muat ulang halaman.</Notice>}
        </>
      )}
      <Notice kind="error">{err}</Notice>
      <button className="btn ghost sm" onClick={link} disabled={busy}>{user.wallet_verified ? "Ganti atau verifikasi ulang wallet" : "Hubungkan dan verifikasi wallet"}</button>
      <p className="hint">Anda hanya menandatangani sebuah pesan untuk membuktikan alamat. Aplikasi tidak pernah meminta private key atau seed phrase.</p>
    </div>
  );
}
