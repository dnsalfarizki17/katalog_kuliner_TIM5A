import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { getAddress } from "ethers";
import {
  hasWallet,
  short,
  connectWallet,
  getActiveWallet,
  switchOrAddChain,
  checkCuratorRole,
  NETWORKS,
  WalletError,
} from "./wallet";
import { api } from "./api";

const WalletContext = createContext(null);

export function WalletProvider({ children }) {
  const [address, setAddress] = useState(null);
  const [chainId, setChainId] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | connecting | connected | error
  const [error, setError] = useState(null);
  const [isCurator, setIsCurator] = useState(null);
  const [isCheckingCurator, setIsCheckingCurator] = useState(false);
  const [expectedChainId, setExpectedChainId] = useState(null);
  const [contractAddress, setContractAddress] = useState(null);

  const hasMetaMask = hasWallet();

  // Muat konfigurasi chain publik dari backend
  useEffect(() => {
    api("/api/chain/config", { auth: false })
      .then((cfg) => {
        const configuredChainId = Number(cfg?.chain_id);
        if (!Number.isSafeInteger(configuredChainId) || configuredChainId <= 0) {
          throw new Error("Backend tidak mengembalikan chain ID yang valid.");
        }
        setExpectedChainId(configuredChainId);
        if (cfg?.contract_address) setContractAddress(cfg.contract_address);
      })
      .catch((err) => {
        setError(`Konfigurasi jaringan belum tersedia: ${err.message || "gagal membaca chain ID backend."}`);
      });
  }, []);

  const verifyCurator = useCallback(
    async (acct, cAddr) => {
      const targetContract = cAddr || contractAddress;
      if (!acct || !targetContract || !hasWallet()) {
        setIsCurator(null);
        return;
      }
      setIsCheckingCurator(true);
      try {
        // checkCuratorRole sekarang menggunakan eth_call langsung, tidak butuh provider
        const result = await checkCuratorRole(targetContract, acct);
        setIsCurator(result);
      } catch {
        setIsCurator(false);
      } finally {
        setIsCheckingCurator(false);
      }
    },
    [contractAddress]
  );

  // Verifikasi CURATOR_ROLE secara otomatis setiap kali akun, jaringan, atau kontrak berubah.
  useEffect(() => {
    if (!address || !contractAddress || !hasMetaMask) {
      setIsCurator(null);
      return;
    }
    if (expectedChainId && chainId && chainId !== expectedChainId) {
      setIsCurator(null);
      return;
    }
    verifyCurator(address, contractAddress);
  }, [address, chainId, expectedChainId, contractAddress, hasMetaMask, verifyCurator]);

  // Inisialisasi: periksa apakah akun sudah terhubung sebelumnya dan dengarkan perubahan wallet/jaringan
  useEffect(() => {
    if (!hasMetaMask) return;

    getActiveWallet().then((active) => {
      if (active) {
        setAddress(active.address);
        setChainId(active.chainId);
        setStatus("connected");
      }
    }).catch((err) => {
      setError(err.message || "Gagal membaca akun atau jaringan dari MetaMask.");
      setStatus("error");
    });

    const handleAccountsChanged = (accounts) => {
      if (!accounts || accounts.length === 0) {
        setAddress(null);
        setStatus("idle");
        setIsCurator(null);
      } else {
        const newAddress = getAddress(accounts[0]);
        setAddress(newAddress);
        setStatus("connected");
      }
    };

    const handleChainChanged = (hexChainId) => {
      const newChainId = parseInt(hexChainId, 16);
      setChainId(newChainId);
    };

    const handleDisconnect = () => {
      setAddress(null);
      setStatus("idle");
      setIsCurator(null);
    };

    if (window.ethereum?.on) {
      window.ethereum.on("accountsChanged", handleAccountsChanged);
      window.ethereum.on("chainChanged", handleChainChanged);
      window.ethereum.on("disconnect", handleDisconnect);
    }

    return () => {
      if (window.ethereum?.removeListener) {
        window.ethereum.removeListener("accountsChanged", handleAccountsChanged);
        window.ethereum.removeListener("chainChanged", handleChainChanged);
        window.ethereum.removeListener("disconnect", handleDisconnect);
      }
    };
  }, [hasMetaMask]);

  const connect = async () => {
    setError(null);
    if (!expectedChainId) {
      const message = "Koneksi wallet ditunda sampai konfigurasi jaringan dari backend berhasil dimuat.";
      setError(message);
      throw new WalletError("chain_config_unavailable", message);
    }
    setStatus("connecting");
    try {
      const res = await connectWallet();
      let currentChainId = res.chainId;

      // Otomatis minta pindah jaringan jika wallet masih berada di chain yang berbeda
      if (expectedChainId && currentChainId !== expectedChainId) {
        try {
          await switchOrAddChain(expectedChainId);
          currentChainId = expectedChainId;
        } catch (switchErr) {
          console.warn("Permintaan pengalihan jaringan otomatis dibatalkan/ditolak:", switchErr);
          const targetName = expectedChainId === 11155111 ? "Sepolia Testnet" : `Chain ${expectedChainId}`;
          setError(`Wallet terhubung, tetapi berada di jaringan berbeda. Pindah ke ${targetName} untuk berinteraksi.`);
        }
      }

      setAddress(res.address);
      setChainId(currentChainId);
      setStatus("connected");
      verifyCurator(res.address, contractAddress);
      return { address: res.address, chainId: currentChainId };
    } catch (err) {
      setStatus("error");
      setError(err.message);
      throw err;
    }
  };

  const disconnect = () => {
    setAddress(null);
    setStatus("idle");
    setError(null);
    setIsCurator(null);
  };

  const switchNetwork = async (targetId) => {
    const id = targetId || expectedChainId;
    if (!id) {
      const message = "Konfigurasi jaringan dari backend belum tersedia.";
      setError(message);
      throw new WalletError("chain_config_unavailable", message);
    }
    setError(null);
    try {
      await switchOrAddChain(id);
      setChainId(id);
      if (address) {
        verifyCurator(address, contractAddress);
      }
    } catch (err) {
      setError(err.message);
      throw err;
    }
  };

  const clearError = () => setError(null);

  const isConnected = Boolean(address && status === "connected");
  const isWrongNetwork = Boolean(isConnected && chainId && expectedChainId && chainId !== expectedChainId);
  const networkInfo = chainId ? NETWORKS[chainId] || { chainName: `Chain ${chainId}`, chainIdNumber: chainId } : null;

  return (
    <WalletContext.Provider
      value={{
        hasMetaMask,
        address,
        shortAddress: short(address),
        chainId,
        expectedChainId,
        contractAddress,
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
        verifyCurator,
        clearError,
      }}
    >
      {children}
    </WalletContext.Provider>
  );
}

export function useWallet() {
  const ctx = useContext(WalletContext);
  if (!ctx) throw new Error("useWallet harus digunakan di dalam WalletProvider.");
  return ctx;
}
