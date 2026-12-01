// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {ERC721} from "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import {ERC721URIStorage} from "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";

/**
 * @title KatalogKuliner
 * @notice ERC-721 untuk edisi digital foto/cerita pada Katalog Pengetahuan Kuliner Lokal Terpadu
 *         (Kelompok 7, Tema P7).
 *
 * Aturan desain (lihat BLOCKCHAIN_DOCUMENTATION.md):
 *  - Hanya akun ber-CURATOR_ROLE yang dapat mint; pemeriksaan dilakukan di kontrak ini.
 *  - Setiap ID karya (mis. "FOOD-001") hanya dapat diterbitkan satu kali, selamanya.
 *  - Token diberikan kepada alamat kreator; transfer mengikuti ERC-721 standar.
 *  - tokenURI bersifat final: tidak ada fungsi untuk mengubah URI/metadata setelah mint.
 *    Perubahan substantif harus diterbitkan sebagai karya/edisi baru dengan ID karya baru.
 *  - Foto dan cerita TIDAK disimpan on-chain; hanya rujukan (tokenURI -> IPFS).
 *
 * Batas klaim: token tidak otomatis membuktikan hak cipta atau keaslian seluruh isi.
 */
contract KatalogKuliner is ERC721URIStorage, AccessControl {
    bytes32 public constant CURATOR_ROLE = keccak256("CURATOR_ROLE");

    uint256 public constant MAX_WORK_ID_LENGTH = 64;
    uint256 public constant MAX_URI_LENGTH = 512;

    struct Work {
        string workId;
        address creator;
    }

    uint256 private _nextTokenId = 1;
    uint256 private _totalIssued;

    mapping(uint256 tokenId => Work) private _works;
    mapping(bytes32 workIdHash => uint256 tokenId) private _tokenOfWork;

    /// @notice Dipancarkan saat karya diterbitkan. workIdHash di-index agar mudah dicari.
    event WorkMinted(
        uint256 indexed tokenId,
        bytes32 indexed workIdHash,
        string workId,
        address indexed creator,
        address curator,
        string tokenURI
    );

    error EmptyWorkId();
    error WorkIdTooLong(uint256 length);
    error EmptyTokenURI();
    error TokenURITooLong(uint256 length);
    error InvalidCreator(address creator);
    error WorkAlreadyIssued(string workId, uint256 tokenId);
    error WorkNotFound(uint256 tokenId);
    error InvalidStartingTokenId(uint256 startingId, uint256 currentNextTokenId);

    constructor(address admin, address initialCurator) ERC721("Katalog Kuliner Lokal", "KKL") {
        require(admin != address(0), "admin: zero address");
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        if (initialCurator != address(0)) {
            _grantRole(CURATOR_ROLE, initialCurator);
        }
    }

    /**
     * @notice Menerbitkan karya sebagai token ERC-721 kepada alamat kreator.
     * @param creator   Alamat kreator penerima token (bukan alamat nol).
     * @param workId    ID karya unik, mis. "FOOD-001" (1..64 byte).
     * @param uri       Token URI final, mis. "ipfs://<CID metadata>".
     */
    function mint(address creator, string calldata workId, string calldata uri)
        external
        onlyRole(CURATOR_ROLE)
        returns (uint256 tokenId)
    {
        if (creator == address(0)) revert InvalidCreator(creator);

        uint256 idLen = bytes(workId).length;
        if (idLen == 0) revert EmptyWorkId();
        if (idLen > MAX_WORK_ID_LENGTH) revert WorkIdTooLong(idLen);

        uint256 uriLen = bytes(uri).length;
        if (uriLen == 0) revert EmptyTokenURI();
        if (uriLen > MAX_URI_LENGTH) revert TokenURITooLong(uriLen);

        bytes32 workIdHash = keccak256(bytes(workId));
        uint256 existing = _tokenOfWork[workIdHash];
        if (existing != 0) revert WorkAlreadyIssued(workId, existing);

        tokenId = _nextTokenId++;
        _tokenOfWork[workIdHash] = tokenId;
        _works[tokenId] = Work({workId: workId, creator: creator});
        _totalIssued += 1;

        _safeMint(creator, tokenId);
        _setTokenURI(tokenId, uri);

        emit WorkMinted(tokenId, workIdHash, workId, creator, msg.sender, uri);
    }

    /// @notice Membaca data karya on-chain.
    function getWork(uint256 tokenId)
        external
        view
        returns (string memory workId, address creator, address currentOwner, string memory uri)
    {
        if (_ownerOf(tokenId) == address(0)) revert WorkNotFound(tokenId);
        Work storage w = _works[tokenId];
        return (w.workId, w.creator, ownerOf(tokenId), tokenURI(tokenId));
    }

    /// @notice Token ID dari ID karya; 0 jika belum diterbitkan.
    function tokenIdOfWork(string calldata workId) external view returns (uint256) {
        return _tokenOfWork[keccak256(bytes(workId))];
    }

    function isWorkIssued(string calldata workId) external view returns (bool) {
        return _tokenOfWork[keccak256(bytes(workId))] != 0;
    }

    function totalIssued() external view returns (uint256) {
        return _totalIssued;
    }

    function totalSupply() external view returns (uint256) {
        return _totalIssued;
    }

    function nextTokenId() external view returns (uint256) {
        return _nextTokenId;
    }

    /// @notice Mengatur tokenId awal sebelum token pertama diterbitkan (untuk sinkronisasi node lokal).
    function initStartingTokenId(uint256 startingId) external onlyRole(DEFAULT_ADMIN_ROLE) {
        if (_totalIssued != 0 || startingId < _nextTokenId) {
            revert InvalidStartingTokenId(startingId, _nextTokenId);
        }
        _nextTokenId = startingId;
    }

    // ---- overrides yang diperlukan Solidity ----

    function supportsInterface(bytes4 interfaceId)
        public
        view
        override(ERC721URIStorage, AccessControl)
        returns (bool)
    {
        return super.supportsInterface(interfaceId);
    }
}
