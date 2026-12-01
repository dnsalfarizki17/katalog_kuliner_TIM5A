import React, { useState, useRef, useEffect } from "react";
import { useWallet } from "./WalletContext";
import { useAuth } from "./auth";

function FoxIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 32 32" fill="none" style={{ flexShrink: 0 }}>
      <path d="M29.6 4.4L18.4 12.6l2.1-4.9L29.6 4.4z" fill="#E2761B" stroke="#E2761B" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M2.4 4.4l11.1 8.3-2-4.9L2.4 4.4zM25 22.3l-3 4.5 6.6 1.8 1.9-6.3H25zM1.5 22.3l1.9 6.3 6.6-1.8-3-4.5H1.5z" fill="#E4761B" stroke="#E4761B" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M9.8 14.1l-1.8 2.7 6.4.3-.2-6.9-4.4 3.9zM22.2 14.1l4.4-3.9-.2 6.9 6.4-.3-1.8-2.7z" fill="#E4761B" stroke="#E4761B" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M10 26.8l3.8-1.8-3.3-2.6L10 26.8zM22 26.8l-.5-4.4-3.3 2.6 3.8 1.8z" fill="#D7C1B3" stroke="#D7C1B3" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M18.2 25l-2.2-.9-2.2.9 2.2 1.5 2.2-1.5z" fill="#233447" stroke="#233447" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M16 22.4l-4.2-1.8 3.3-2.6.9 4.4zm0 0l.9-4.4 3.3 2.6-4.2 1.8z" fill="#CD6116" stroke="#CD6116" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M18.4 12.6l-2.4 4.7 4.2 1.8.2-6.9-2-4.9.04 5.3zm-4.8 0l2-4.9.04 5.3.2 6.9 4.2-1.8-2.4-4.7z" fill="#E4751F" stroke="#E4751F" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function WalletButton() {
  const {
    hasMetaMask,
    address,
    shortAddress,
    chainId,
    expectedChainId,
    networkInfo,
    isWrongNetwork,
    isConnected,
    isCurator,
    isCheckingCurator,
    status,
    error,
    connect,
    disconnect,
    switchNetwork,
    clearError,
  } = useWallet();

  const { user } = useAuth() || {};

  // Deteksi peran terpadu (Smart Contract On-Chain + Profil Web)
  let detectedRole = "Pengunjung";
  let roleBadgeClass = "muted";
  let roleDetail = "Pengunjung umum (dapat menjelajah galeri dan memverifikasi sertifikat token karya).";

  if (isCurator) {
    detectedRole = "Kurator";
    roleBadgeClass = "approved";
    roleDetail = "Terotorisasi CURATOR_ROLE di Smart Contract (memiliki wewenang menerbitkan token karya ke blockchain).";
  } else if (user?.role === "curator") {
    detectedRole = "Kurator Web";
    roleBadgeClass = "approved";
    roleDetail = "Akun kurator terdaftar di platform.";
  } else if (user?.role === "creator" || (user?.wallet_address && address && user.wallet_address.toLowerCase() === address.toLowerCase())) {
    detectedRole = "Kontributor / Kreator";
    roleBadgeClass = "demo";
    roleDetail = "Kontributor karya kuliner (penerima resmi sertifikat token hak cipta).";
  } else if (user?.role === "visitor") {
    detectedRole = "Pengunjung Terdaftar";
    roleBadgeClass = "muted";
    roleDetail = "Pengunjung terdaftar di platform.";
  }

  const [open, setOpen] = useState(false);
  const [showNoWalletModal, setShowNoWalletModal] = useState(false);
  const [copied, setCopied] = useState(false);
  const dropdownRef = useRef(null);

  // Tutup dropdown jika klik di luar
  useEffect(() => {
    function handleClickOutside(e) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleConnectClick = async () => {
    if (!hasMetaMask) {
      setShowNoWalletModal(true);
      return;
    }
    try {
      await connect();
    } catch {
      // Error disimpan di context
    }
  };

  const handleCopy = () => {
    if (!address) return;
    navigator.clipboard.writeText(address);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="wallet-widget" ref={dropdownRef} style={{ position: "relative" }}>
      {!isConnected ? (
        <button
          className="btn sm wallet-btn"
          onClick={handleConnectClick}
          disabled={status === "connecting"}
          title="Hubungkan dompet MetaMask"
          style={{ display: "inline-flex", alignItems: "center", gap: "0.45rem" }}
        >
          <FoxIcon />
          <span>{status === "connecting" ? "Menghubungkan…" : "Hubungkan Wallet"}</span>
        </button>
      ) : (
        <div style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
          {/* Status Chip / Network (hanya tampil jika jaringan salah) */}
          {isWrongNetwork && (
            <button
              className="wallet-pill wrong"
              onClick={() => switchNetwork(expectedChainId)}
              title={`Pindah ke jaringan chainId ${expectedChainId}`}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "0.35rem",
                background: "var(--sambal-soft)",
                color: "var(--sambal)",
                border: "1.5px solid var(--sambal)",
                borderRadius: "999px",
                padding: "0.2rem 0.55rem",
                fontSize: "0.78rem",
                fontWeight: 650,
                cursor: "pointer",
              }}
            >
              <span
                style={{
                  width: 7,
                  height: 7,
                  borderRadius: "50%",
                  background: "var(--sambal)",
                  display: "inline-block",
                }}
              />
              <span>Jaringan Salah</span>
            </button>
          )}

          {/* Connected Address Button */}
          <button
            className="btn ghost sm wallet-connected-btn"
            onClick={() => setOpen(!open)}
            aria-haspopup="menu"
            aria-expanded={open}
            style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem", fontWeight: 700 }}
          >
            <FoxIcon />
            <span className="mono">{shortAddress}</span>
            <span
              className={`badge ${roleBadgeClass}`}
              style={{ fontSize: "0.7rem", padding: "0.1rem 0.35rem", marginLeft: "0.2rem" }}
            >
              {detectedRole}
            </span>
            <span style={{ fontSize: "0.7rem", opacity: 0.7 }}>▾</span>
          </button>
        </div>
      )}

      {/* Error notification jika ada */}
      {error && !open && (
        <div
          className="notice error"
          style={{
            position: "absolute",
            top: "100%",
            right: 0,
            marginTop: "0.4rem",
            width: 280,
            zIndex: 40,
            fontSize: "0.82rem",
            boxShadow: "0 4px 14px rgba(0,0,0,0.12)",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
            <span>{error}</span>
            <button
              onClick={clearError}
              style={{ background: "none", border: "none", cursor: "pointer", fontWeight: "bold" }}
            >
              ×
            </button>
          </div>
        </div>
      )}

      {/* Dropdown Menu */}
      {open && isConnected && (
        <div
          className="panel wallet-dropdown"
          style={{
            position: "absolute",
            top: "100%",
            right: 0,
            marginTop: "0.5rem",
            width: 300,
            zIndex: 50,
            padding: "1rem",
            boxShadow: "0 8px 24px rgba(0,0,0,0.14)",
            borderRadius: "8px",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
            <span className="small muted" style={{ fontWeight: 650 }}>MetaMask Terhubung</span>
            <span
              style={{
                fontSize: "0.75rem",
                background: "var(--pandan-soft)",
                color: "var(--pandan)",
                padding: "0.1rem 0.4rem",
                borderRadius: "4px",
                fontWeight: 650,
              }}
            >
              Active
            </span>
          </div>

          {/* Alamat Lengkap */}
          <div style={{ marginBottom: "0.8rem", background: "var(--paper)", padding: "0.5rem", borderRadius: "5px" }}>
            <div className="small muted" style={{ fontSize: "0.75rem", marginBottom: "0.2rem" }}>Alamat Dompet</div>
            <div className="mono small" style={{ wordBreak: "break-all", fontSize: "0.8rem" }}>{address}</div>
            <button
              className="btn ghost sm"
              onClick={handleCopy}
              style={{ marginTop: "0.4rem", width: "100%", padding: "0.2rem 0.5rem", fontSize: "0.75rem" }}
            >
              {copied ? "✓ Alamat Disalin!" : "Salin Alamat"}
            </button>
          </div>

          {/* Status Jaringan */}
          <div style={{ marginBottom: "0.8rem" }}>
            <div className="small muted" style={{ fontSize: "0.75rem" }}>Jaringan Aktif</div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "0.2rem" }}>
              <span className="small" style={{ fontWeight: 600 }}>{networkInfo?.chainName || `Chain ID ${chainId}`}</span>
              <span className="mono small muted">#{chainId}</span>
            </div>
            {isWrongNetwork && (
              <div style={{ marginTop: "0.4rem" }}>
                <div className="small" style={{ color: "var(--sambal)", marginBottom: "0.3rem" }}>
                  Diperlukan chainId {expectedChainId} ({expectedChainId === 11155111 ? "Sepolia" : "Hardhat Local"}).
                </div>
                <button
                  className="btn sm kunyit"
                  onClick={() => switchNetwork(expectedChainId)}
                  style={{ width: "100%", padding: "0.3rem", fontSize: "0.8rem" }}
                >
                  Pindah ke Jaringan yang Benar
                </button>
              </div>
            )}
          </div>

          {/* Status Role & Otorisasi Terpadu */}
          <div style={{ marginBottom: "0.9rem", borderTop: "1px solid var(--line)", paddingTop: "0.6rem" }}>
            <div className="small muted" style={{ fontSize: "0.75rem" }}>Peran Wallet Terdeteksi</div>
            <div style={{ marginTop: "0.3rem" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", marginBottom: "0.25rem" }}>
                <span className={`badge ${roleBadgeClass}`} style={{ fontSize: "0.78rem" }}>
                  {detectedRole}
                </span>
                {isCurator && (
                  <span style={{ fontSize: "0.72rem", color: "var(--pandan)", fontWeight: 700 }}>
                    ✓ Hak On-Chain
                  </span>
                )}
              </div>
              <div className="small muted" style={{ fontSize: "0.75rem", lineHeight: 1.4 }}>
                {isCheckingCurator ? "Memeriksa status on-chain…" : roleDetail}
              </div>
            </div>
          </div>

          {/* Tombol Disconnect */}
          <button
            className="btn ghost danger sm"
            onClick={() => {
              disconnect();
              setOpen(false);
            }}
            style={{ width: "100%", padding: "0.4rem", fontSize: "0.8rem" }}
          >
            Putuskan Wallet
          </button>
        </div>
      )}

      {/* Modal jika MetaMask belum terpasang */}
      {showNoWalletModal && (
        <div
          className="modal-backdrop"
          onClick={() => setShowNoWalletModal(false)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 26, 51, 0.6)",
            display: "grid",
            placeItems: "center",
            zIndex: 9999,
            padding: "1rem",
          }}
        >
          <div
            className="panel"
            onClick={(e) => e.stopPropagation()}
            style={{
              maxWidth: 420,
              width: "100%",
              background: "#fff",
              padding: "1.75rem",
              borderRadius: "8px",
              boxShadow: "0 12px 36px rgba(0,0,0,0.2)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "0.6rem", marginBottom: "1rem" }}>
              <FoxIcon />
              <h2 style={{ margin: 0, fontSize: "1.3rem" }}>MetaMask Diperlukan</h2>
            </div>
            <p className="small muted" style={{ marginBottom: "1rem", lineHeight: 1.6 }}>
              Ekstensi MetaMask tidak ditemukan pada browser ini. Untuk menghubungkan dompet Web3, memverifikasi kepemilikan akun, dan menandatangani transaksi pencatatan ke blockchain, silakan pasang MetaMask terlebih dahulu.
            </p>
            <div style={{ display: "flex", gap: "0.6rem", justifyContent: "flex-end" }}>
              <button className="btn ghost sm" onClick={() => setShowNoWalletModal(false)}>
                Tutup
              </button>
              <a
                className="btn sm kunyit"
                href="https://metamask.io/download/"
                target="_blank"
                rel="noreferrer"
                style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}
              >
                Unduh MetaMask
              </a>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
