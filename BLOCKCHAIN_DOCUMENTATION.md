# BLOCKCHAIN_DOCUMENTATION

Kontrak: `blockchain/contracts/KatalogKuliner.sol` (Solidity 0.8.28, OpenZeppelin v5: `ERC721URIStorage` + `AccessControl`). Nama token "Katalog Kuliner Lokal" (KKL).

## Antarmuka
| Fungsi | Keterangan |
|---|---|
| `mint(creator, workId, uri)` | hanya `CURATOR_ROLE`; mengembalikan `tokenId` (mulai 1, berurutan) |
| `getWork(tokenId)` | `workId, creator, currentOwner, uri` |
| `tokenIdOfWork(workId)` / `isWorkIssued(workId)` | 0/false bila belum terbit |
| `totalIssued()` | jumlah karya terbit |
| ERC-721 standar | `ownerOf`, `balanceOf`, `transferFrom`, `safeTransferFrom`, `approve`, `setApprovalForAll`, `tokenURI`, ERC-165 |
| Event | `WorkMinted(tokenId, workIdHash, workId, creator, curator, tokenURI)` + `Transfer` standar |

Data on-chain: ID karya, alamat kreator (tetap tercatat walau token berpindah), token ID, pemilik (ERC-721), tokenURI. Foto/cerita/sumber/lisensi hanya dirujuk lewat `ipfs://`.

## Aturan keamanan dan penegakannya
| Aturan proposal | Implementasi | Dibuktikan oleh tes |
|---|---|---|
| Hanya kurator/admin berwenang yang mint, dicek di kontrak | `onlyRole(CURATOR_ROLE)`; admin (`DEFAULT_ADMIN_ROLE`) memberi/mencabut peran | tes 2, role grant/revoke |
| ID karya tidak dipakai ulang | `_tokenOfWork[hash]`; revert `WorkAlreadyIssued` walau token sudah ditransfer | tes 5 |
| Penerima divalidasi | tolak alamat nol (`InvalidCreator`); `_safeMint` menolak kontrak non-receiver | tes 3 |
| Parameter valid | ID 1–64 byte, URI 1–512 byte | tes 4 |
| URI/metadata final tidak diubah diam-diam | tidak ada fungsi set/update/burn URI | tes immutabilitas (daftar fungsi) |
| Transfer sesuai ERC-721 | tidak dioverride; kurator/admin **tidak** punya hak transfer atas token orang lain | tes 8, 9, 10 |
| Perubahan substantif = edisi baru | diterbitkan dengan ID karya baru (aturan proses; kontrak menolak ID lama) | tes 5 |

## Pengujian
`cd blockchain && npx hardhat test` -> **20 tes lulus** (12 skenario wajib proposal + role, ERC-165, approval, immutabilitas, gas). Hasil terakhir dijalankan 2026-11-19.

`npx hardhat coverage` (kode buatan kelompok, `KatalogKuliner.sol`): **Statements 100%, Branches 100%, Functions 100%, Lines 100%**; tidak ada baris tidak tercakup. Pengecualian: kode OpenZeppelin tidak dihitung. Catatan jujur: coverage 100% tidak menjamin tanpa bug; tidak ada audit keamanan eksternal.

Gas (jaringan Hardhat lokal, tes tanpa instrumentasi): mint ≈ **266.181**, transfer ≈ **55.121**. Angka dari run coverage (≈269 ribu) terinstrumentasi dan tidak representatif. Gas deploy lokal tercatat pada `deployments/localhost-31337.json` saat deploy. **Gas Sepolia belum diukur.**

## Deploy
Lokal: `cd blockchain && npx hardhat node` lalu terminal lain `npx hardhat run scripts/deploy.js --network localhost`. Skrip menulis `deployments/<network>-<chainId>.json` (alamat, chainId, tx hash deploy, blok, status, gasUsed, ABI) dan `abi/KatalogKuliner.json`. Isi `CONTRACT_ADDRESS` pada `.env`. Deployment lokal ditandai "BUKAN bukti Sepolia".

Sepolia (**belum dilakukan**; butuh persetujuan eksplisit):
1. Siapkan akun latihan (MetaMask) dengan ETH testnet, tanpa dana nyata.
2. Isi `.env`: `SEPOLIA_RPC_URL`, `DEPLOYER_PRIVATE_KEY` (akun latihan), `CURATOR_ADDRESS`, `ADMIN_ADDRESS`, `CONFIRM_REAL_NETWORK_DEPLOY=yes`.
3. `npx hardhat run scripts/deploy.js --network sepolia`.
4. Pada `.env` aplikasi: `CHAIN_ID=11155111`, `CHAIN_NAME=Sepolia`, `CONTRACT_ADDRESS`, `EXPLORER_TX_URL=https://sepolia.etherscan.io/tx/`.
5. Catat chain ID, alamat, ABI, status, event, receipt, gasUsed dari berkas deployment dan dari mint/transfer yang dilakukan lewat aplikasi.
Skrip menolak deploy ke jaringan publik tanpa `CONFIRM_REAL_NETWORK_DEPLOY=yes`. Private key hanya dipakai skrip CLI ini; aplikasi web dan backend tidak pernah memegang private key. Aplikasi meminta tanda tangan lewat MetaMask.

## Integrasi dengan aplikasi
Backend membaca (read-only via web3.py) receipt dan event setelah kurator mengirim `tx_hash`, dan menolak bila: chainId RPC berbeda, tujuan bukan kontrak katalog, status 0 (revert), event `WorkMinted` tidak ada, atau `workId`/`creator`/`tokenURI` tidak cocok dengan yang disiapkan. Status `published` hanya setelah semua cocok (uji: `backend/tests/test_chain_e2e.py`, `e2e/run_e2e.py`).

## Batas klaim
Token merekam kepemilikan edisi digital dan rujukan metadata. Token tidak otomatis membuktikan hak cipta, keaslian seluruh isi, atau kepemilikan resep.
