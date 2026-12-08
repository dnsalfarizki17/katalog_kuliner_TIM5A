import assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { Interface } from "ethers";
import { connectWallet, getActiveWallet, sendMint, switchOrAddChain, watchAssetInWallet } from "../src/wallet.js";

const originalWindow = globalThis.window;

afterEach(() => {
  if (originalWindow === undefined) {
    delete globalThis.window;
  } else {
    globalThis.window = originalWindow;
  }
});

test("connectWallet fails explicitly when the active chain cannot be read", async () => {
  globalThis.window = {
    ethereum: {
      request: async ({ method }) => {
        if (method === "eth_requestAccounts") return ["0x0000000000000000000000000000000000000001"];
        throw new Error("RPC unavailable");
      },
    },
  };

  await assert.rejects(connectWallet(), (error) => error.code === "chain_unavailable");
});

test("getActiveWallet surfaces wallet read errors instead of claiming no account", async () => {
  globalThis.window = {
    ethereum: {
      request: async () => {
        throw new Error("Wallet unavailable");
      },
    },
  };

  await assert.rejects(getActiveWallet(), (error) => error.code === "other");
});

test("switchOrAddChain rejects if the wallet remains on a different chain", async () => {
  globalThis.window = {
    ethereum: {
      request: async ({ method }) => {
        if (method === "wallet_switchEthereumChain") return null;
        if (method === "eth_chainId") return "0x1";
        throw new Error(`Unexpected request: ${method}`);
      },
    },
  };

  await assert.rejects(switchOrAddChain(11155111), (error) => error.code === "wrong_network");
});

test("switchOrAddChain switches after adding a previously unknown network", async () => {
  let chainId = "0x1";
  let switchAttempts = 0;
  const methods = [];
  globalThis.window = {
    ethereum: {
      request: async ({ method }) => {
        methods.push(method);
        if (method === "wallet_switchEthereumChain" && switchAttempts++ === 0) {
          throw Object.assign(new Error("Unrecognized chain"), { code: 4902 });
        }
        if (method === "wallet_addEthereumChain") return null;
        if (method === "wallet_switchEthereumChain") {
          chainId = "0xaa36a7";
          return null;
        }
        if (method === "eth_chainId") return chainId;
        throw new Error(`Unexpected request: ${method}`);
      },
    },
  };

  await switchOrAddChain(11155111);
  assert.deepEqual(methods, [
    "wallet_switchEthereumChain",
    "wallet_addEthereumChain",
    "wallet_switchEthereumChain",
    "eth_chainId",
  ]);
});

test("sendMint stops before wallet approval when the account lacks curator role", async () => {
  const contractInterface = new Interface([
    "function CURATOR_ROLE() view returns (bytes32)",
    "function hasRole(bytes32 role, address account) view returns (bool)",
  ]);
  const requestedMethods = [];
  globalThis.window = {
    ethereum: {
      request: async ({ method, params }) => {
        requestedMethods.push(method);
        if (method === "eth_requestAccounts") return ["0x0000000000000000000000000000000000000001"];
        if (method === "eth_chainId") return "0xaa36a7";
        if (method === "eth_getCode") return "0x60806040";
        if (method === "eth_call" && params[0].data === contractInterface.encodeFunctionData("CURATOR_ROLE")) {
          return contractInterface.encodeFunctionResult("CURATOR_ROLE", ["0x" + "11".repeat(32)]);
        }
        if (method === "eth_call") return contractInterface.encodeFunctionResult("hasRole", [false]);
        throw new Error(`Unexpected request: ${method}`);
      },
    },
  };

  await assert.rejects(
    sendMint({
      contractAddress: "0x0000000000000000000000000000000000000002",
      chainId: 11155111,
      expectedSigner: "0x0000000000000000000000000000000000000001",
      creator: "0x0000000000000000000000000000000000000003",
      workId: "FOOD-001",
      tokenUri: "ipfs://metadata",
    }),
    (error) => error.code === "unauthorized_curator"
  );
  assert.equal(requestedMethods.includes("eth_sendTransaction"), false);
});

test("sendMint stops if the wallet changes chain after curator authorization", async () => {
  const contractInterface = new Interface([
    "function CURATOR_ROLE() view returns (bytes32)",
    "function hasRole(bytes32 role, address account) view returns (bool)",
  ]);
  let chainReads = 0;
  const requestedMethods = [];
  globalThis.window = {
    ethereum: {
      request: async ({ method, params }) => {
        requestedMethods.push(method);
        if (method === "eth_requestAccounts" || method === "eth_accounts") {
          return ["0x0000000000000000000000000000000000000001"];
        }
        if (method === "eth_chainId") return ++chainReads === 1 ? "0xaa36a7" : "0x1";
        if (method === "eth_getCode") return "0x60806040";
        if (method === "eth_call" && params[0].data === contractInterface.encodeFunctionData("CURATOR_ROLE")) {
          return contractInterface.encodeFunctionResult("CURATOR_ROLE", ["0x" + "11".repeat(32)]);
        }
        if (method === "eth_call") return contractInterface.encodeFunctionResult("hasRole", [true]);
        throw new Error(`Unexpected request: ${method}`);
      },
    },
  };

  await assert.rejects(
    sendMint({
      contractAddress: "0x0000000000000000000000000000000000000002",
      chainId: 11155111,
      expectedSigner: "0x0000000000000000000000000000000000000001",
      creator: "0x0000000000000000000000000000000000000003",
      workId: "FOOD-001",
      tokenUri: "ipfs://metadata",
    }),
    (error) => error.code === "wrong_network"
  );
  assert.equal(requestedMethods.includes("eth_sendTransaction"), false);
});

test("watchAssetInWallet never falls back to treating an NFT as an ERC-20 token", async () => {
  const methods = [];
  globalThis.window = {
    ethereum: {
      request: async ({ method }) => {
        methods.push(method);
        throw new Error("Unsupported asset type");
      },
    },
  };

  const originalWarn = console.warn;
  console.warn = () => {};
  try {
    assert.equal(await watchAssetInWallet({ contractAddress: "0x0000000000000000000000000000000000000001", tokenId: 7 }), false);
  } finally {
    console.warn = originalWarn;
  }
  assert.deepEqual(methods, ["wallet_watchAsset"]);
});
