// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// Test contracts for an article. Not audited. Do not deploy.
/// Each case has a vulnerable contract and the fixed one; both use OpenZeppelin v5.7.0 MerkleProof.

import {MerkleProof} from "./vendor/oz-v5.7.0/MerkleProof.sol";
import {Ledger} from "./Common.sol";

// ---- 1. 64-byte leaf hashed once ---------------------------------------------------------

/// leaf = keccak256(abi.encode(voucherId, amount)): one keccak256 of exactly 64 bytes.
contract VoucherSingleHash is Ledger {
    bytes32 public immutable root;
    mapping(bytes32 => bool) public used;

    constructor(bytes32 r) {
        root = r;
    }

    function redeem(uint256 voucherId, uint256 amount, bytes32[] calldata proof) external {
        bytes32 leaf = keccak256(abi.encode(voucherId, amount));
        require(!used[leaf], "used");
        require(MerkleProof.verifyCalldata(proof, root, leaf), "proof");
        used[leaf] = true;
        _pay(msg.sender, amount);
    }
}

// Fix: hash the encoded leaf twice, as the StandardMerkleTree of the OpenZeppelin merkle-tree JS library does.
contract VoucherDoubleHash is Ledger {
    bytes32 public immutable root;
    mapping(bytes32 => bool) public used;

    constructor(bytes32 r) {
        root = r;
    }

    function redeem(uint256 voucherId, uint256 amount, bytes32[] calldata proof) external {
        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(voucherId, amount))));
        require(!used[leaf], "used");
        require(MerkleProof.verifyCalldata(proof, root, leaf), "proof");
        used[leaf] = true;
        _pay(msg.sender, amount);
    }
}

// ---- 2. abi.encodePacked with two dynamic values -------------------------------------------

contract PackedAllowlist {
    bytes32 public immutable root;

    constructor(bytes32 r) {
        root = r;
    }

    function leafOf(string calldata handle, string calldata code) public pure returns (bytes32) {
        return keccak256(bytes.concat(keccak256(abi.encodePacked(handle, code))));
    }

    function isListed(string calldata handle, string calldata code, bytes32[] calldata proof)
        external
        view
        returns (bool)
    {
        return MerkleProof.verifyCalldata(proof, root, leafOf(handle, code));
    }
}

/// Fix: abi.encode writes each string's offset and length, so the split point is part of the hash.
contract EncodedAllowlist {
    bytes32 public immutable root;

    constructor(bytes32 r) {
        root = r;
    }

    function leafOf(string calldata handle, string calldata code) public pure returns (bytes32) {
        return keccak256(bytes.concat(keccak256(abi.encode(handle, code))));
    }

    function isListed(string calldata handle, string calldata code, bytes32[] calldata proof)
        external
        view
        returns (bool)
    {
        return MerkleProof.verifyCalldata(proof, root, leafOf(handle, code));
    }
}

// ---- 3. leaf that does not name the claimant -------------------------------------------------

/// leaf = H(H(index, amount)); the payment goes to msg.sender.
contract AnonymousDrop is Ledger {
    bytes32 public immutable root;
    mapping(uint256 => bool) public claimed;

    constructor(bytes32 r) {
        root = r;
    }

    function claim(uint256 index, uint256 amount, bytes32[] calldata proof) external {
        require(!claimed[index], "claimed");
        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(index, amount))));
        require(MerkleProof.verifyCalldata(proof, root, leaf), "proof");
        claimed[index] = true;
        _pay(msg.sender, amount);
    }
}

/// Fix: the leaf names the account, and the account is paid, whoever sends the transaction.
contract BoundDrop is Ledger {
    bytes32 public immutable root;
    mapping(uint256 => bool) public claimed;

    constructor(bytes32 r) {
        root = r;
    }

    function claim(uint256 index, address account, uint256 amount, bytes32[] calldata proof) external {
        require(!claimed[index], "claimed");
        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(index, account, amount))));
        require(MerkleProof.verifyCalldata(proof, root, leaf), "proof");
        claimed[index] = true;
        _pay(account, amount);
    }
}

// ---- 4. leaf without chain id or contract ----------------------------------------------------

contract ChainlessDrop is Ledger {
    bytes32 public immutable root;
    mapping(uint256 => bool) public claimed;

    constructor(bytes32 r) {
        root = r;
    }

    function claim(uint256 index, address account, uint256 amount, bytes32[] calldata proof) external {
        require(!claimed[index], "claimed");
        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(index, account, amount))));
        require(MerkleProof.verifyCalldata(proof, root, leaf), "proof");
        claimed[index] = true;
        _pay(account, amount);
    }
}

/// Fix: the leaf commits to the chain id and to the contract that pays.
contract ScopedDrop is Ledger {
    bytes32 public immutable root;
    mapping(uint256 => bool) public claimed;

    constructor(bytes32 r) {
        root = r;
    }

    function leafOf(uint256 index, address account, uint256 amount) public view returns (bytes32) {
        return keccak256(bytes.concat(keccak256(abi.encode(block.chainid, address(this), index, account, amount))));
    }

    function claim(uint256 index, address account, uint256 amount, bytes32[] calldata proof) external {
        require(!claimed[index], "claimed");
        require(MerkleProof.verifyCalldata(proof, root, leafOf(index, account, amount)), "proof");
        claimed[index] = true;
        _pay(account, amount);
    }
}

// ---- 5. claim record keyed by an index the leaf does not contain ------------------------------

contract FreeIndexDrop is Ledger {
    bytes32 public immutable root;
    mapping(uint256 => bool) public claimed;

    constructor(bytes32 r) {
        root = r;
    }

    function claim(uint256 index, address account, uint256 amount, bytes32[] calldata proof) external {
        require(!claimed[index], "claimed");
        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(account, amount))));
        require(MerkleProof.verifyCalldata(proof, root, leaf), "proof");
        claimed[index] = true;
        _pay(account, amount);
    }
}

// ---- 6. empty multiproof ------------------------------------------------------------------

/// A keeper settles a batch of leaves and earns a fixed fee per call.
contract KeeperBatch is Ledger {
    bytes32 public immutable root;
    uint256 public constant FEE = 1 ether;
    bool public immutable rejectEmpty;
    mapping(bytes32 => bool) public settled;

    constructor(bytes32 r, bool rejectEmpty_) {
        root = r;
        rejectEmpty = rejectEmpty_;
    }

    function settle(bytes32[] calldata proof, bool[] calldata flags, bytes32[] calldata leaves) external {
        if (rejectEmpty) require(leaves.length > 0, "empty batch");
        require(MerkleProof.multiProofVerifyCalldata(proof, flags, root, leaves), "proof");
        for (uint256 i = 0; i < leaves.length; i++) {
            require(!settled[leaves[i]], "settled");
            settled[leaves[i]] = true;
        }
        _pay(msg.sender, FEE);
    }
}

// ---- 8. claim records that reset with the root (model of KarmaAirdrop, Status Network) --------

contract EpochDrop is Ledger {
    address public immutable owner;
    bool public immutable guardClaim;
    bool public paused;
    bytes32 public merkleRoot;
    uint256 public epoch;
    mapping(uint256 => mapping(uint256 => bool)) public claimed; // epoch => index => claimed

    constructor(bool guardClaim_) {
        owner = msg.sender;
        guardClaim = guardClaim_;
    }

    function setPaused(bool p) external {
        require(msg.sender == owner, "owner");
        paused = p;
    }

    function setMerkleRoot(bytes32 r) external {
        require(msg.sender == owner, "owner");
        if (merkleRoot != bytes32(0)) {
            require(paused, "must be paused");
            epoch++; // a new root opens a new claim record
        }
        merkleRoot = r;
    }

    function claim(uint256 index, address account, uint256 amount, bytes32[] calldata proof) external {
        if (guardClaim) require(!paused, "paused"); // the fix: whenNotPaused
        require(!claimed[epoch][index], "claimed");
        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(index, account, amount))));
        require(MerkleProof.verifyCalldata(proof, merkleRoot, leaf), "proof");
        claimed[epoch][index] = true;
        _pay(account, amount);
    }
}

// ---- 9. zero root counted as confirmed (model of Nomad's Replica) -----------------------------

contract ZeroRootReplica {
    bool public immutable rejectZero;
    mapping(bytes32 => uint256) public confirmAt; // root => time it becomes acceptable
    mapping(bytes32 => bytes32) public messages; // message hash => root it was proven against
    mapping(bytes32 => bool) public processed;

    constructor(bool rejectZero_) {
        rejectZero = rejectZero_;
    }

    function initialize(bytes32 committedRoot) external {
        if (rejectZero) require(committedRoot != bytes32(0), "zero root");
        confirmAt[committedRoot] = 1;
    }

    function acceptableRoot(bytes32 root) public view returns (bool) {
        if (rejectZero && root == bytes32(0)) return false;
        uint256 t = confirmAt[root];
        if (t == 0) return false;
        return block.timestamp >= t;
    }

    function prove(bytes32 messageHash, bytes32[] calldata proof, bytes32 root) external {
        require(acceptableRoot(root), "root");
        require(MerkleProof.verifyCalldata(proof, root, messageHash), "proof");
        messages[messageHash] = root;
    }

    /// Never proven: messages[h] is the default value, bytes32(0).
    function process(bytes calldata message) external returns (bool) {
        bytes32 h = keccak256(message);
        require(!processed[h], "processed");
        require(acceptableRoot(messages[h]), "not proven");
        processed[h] = true;
        return true;
    }
}
