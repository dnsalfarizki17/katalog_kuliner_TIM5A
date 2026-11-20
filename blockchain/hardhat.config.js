require("@nomicfoundation/hardhat-toolbox");
require("dotenv").config({ path: require("path").resolve(__dirname, "../.env") });
const { subtask } = require("hardhat/config");
const { TASK_COMPILE_SOLIDITY_GET_SOLC_BUILD } = require("hardhat/builtin-tasks/task-names");

/**
 * Hardhat biasanya mengunduh compiler solc dari binaries.soliditylang.org.
 * Pada lingkungan dengan akses jaringan terbatas, kita memakai solc-js dari paket npm `solc`
 * (versi dikunci di package.json). Set USE_NATIVE_SOLC=1 untuk memakai unduhan standar Hardhat.
 */
const SOLC_VERSION = "0.8.28";
if (!process.env.USE_NATIVE_SOLC) {
  subtask(TASK_COMPILE_SOLIDITY_GET_SOLC_BUILD, async (args, hre, runSuper) => {
    if (args.solcVersion === SOLC_VERSION) {
      const solcjs = require("solc");
      return {
        compilerPath: require.resolve("solc/soljson.js"),
        isSolcJs: true,
        version: SOLC_VERSION,
        longVersion: solcjs.version(),
      };
    }
    return runSuper();
  });
}

const SEPOLIA_RPC_URL = process.env.SEPOLIA_RPC_URL || "";
// Kunci deployer HANYA untuk deployment CLI opsional dan HARUS akun latihan.
// Aplikasi web tidak pernah memakai/menyimpan private key: transaksi publikasi ditandatangani via MetaMask.
const DEPLOYER_PRIVATE_KEY = process.env.DEPLOYER_PRIVATE_KEY || "";

/** @type import('hardhat/config').HardhatUserConfig */
module.exports = {
  solidity: {
    version: SOLC_VERSION,
    settings: { optimizer: { enabled: true, runs: 200 }, evmVersion: "cancun" },
  },
  networks: {
    // HARDHAT_NO_THROW=1: transaksi revert tetap ditambang (status 0) agar dapat diuji dari sisi backend.
    hardhat: { chainId: 31337, throwOnTransactionFailures: !process.env.HARDHAT_NO_THROW },
    localhost: { url: "http://127.0.0.1:8545", chainId: 31337 },
    ...(SEPOLIA_RPC_URL
      ? {
          sepolia: {
            url: SEPOLIA_RPC_URL,
            chainId: 11155111,
            accounts: DEPLOYER_PRIVATE_KEY ? [DEPLOYER_PRIVATE_KEY] : [],
          },
        }
      : {}),
  },
  // Opsional: verifikasi kode sumber di Etherscan (`npx hardhat verify`). Kosong = tidak dipakai.
  etherscan: { apiKey: process.env.ETHERSCAN_API_KEY || "" },
  paths: { sources: "./contracts", tests: "./test", cache: "./cache", artifacts: "./artifacts" },
  mocha: { timeout: 120000 },
};
