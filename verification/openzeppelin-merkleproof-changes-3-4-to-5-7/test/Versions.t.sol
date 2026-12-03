// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// Behaviour of OpenZeppelin's MerkleProof across releases. Test code for an article. Not audited.

import {MerkleProof as MP442} from "../src/vendor/oz-v4.4.2/MerkleProof.sol";
import {MerkleProof as MP483} from "../src/vendor/oz-v4.8.3/MerkleProof.sol";
import {MerkleProof as MP496} from "../src/vendor/oz-v4.9.6/MerkleProof.sol";
import {MerkleProof as MP502} from "../src/vendor/oz-v5.0.2/MerkleProof.sol";
import {MerkleProof as MP570} from "../src/vendor/oz-v5.7.0/MerkleProof.sol";
import {Hashes} from "../src/vendor/oz-v5.7.0/Hashes.sol";

/// Minimal cheatcode interface, so the project needs no forge-std.
interface Vm {
    function expectRevert(bytes calldata reason) external;
    function expectRevert(bytes4 selector) external;
}

Vm constant VM = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

/// Library calls behind external functions, so expectRevert can catch a revert.
contract Multi {
    function v483(bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) external pure returns (bool) {
        return MP483.multiProofVerify(p, f, r, l);
    }

    function v496(bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) external pure returns (bool) {
        return MP496.multiProofVerify(p, f, r, l);
    }

    function v502(bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) external pure returns (bool) {
        return MP502.multiProofVerify(p, f, r, l);
    }

    function v570(bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) external pure returns (bool) {
        return MP570.multiProofVerify(p, f, r, l);
    }

    function v570Calldata(bytes32[] calldata p, bool[] calldata f, bytes32 r, bytes32[] memory l)
        external
        pure
        returns (bool)
    {
        return MP570.multiProofVerifyCalldata(p, f, r, l);
    }
}

contract VersionsTest {
    bytes4 constant INVALID_MULTIPROOF = bytes4(keccak256("MerkleProofInvalidMultiproof()"));
    Multi internal m = new Multi();

    function _sorted(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return a < b ? keccak256(abi.encode(a, b)) : keccak256(abi.encode(b, a));
    }

    /// Ordered (non-commutative) pair hash, as a custom hasher for the 5.1+ variants.
    function _ordered(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return keccak256(abi.encode(a, b));
    }

    function _leaves() internal pure returns (bytes32[8] memory l) {
        for (uint256 i = 0; i < 8; i++) {
            l[i] = keccak256(bytes.concat(keccak256(abi.encode(i))));
        }
    }

    /// Eight leaves, sorted-pair tree; returns the root and the proof of leaf 5.
    function _tree() internal pure returns (bytes32 root, bytes32[] memory proof, bytes32 leaf) {
        bytes32[8] memory l = _leaves();
        bytes32 n01 = _sorted(l[0], l[1]);
        bytes32 n23 = _sorted(l[2], l[3]);
        bytes32 n45 = _sorted(l[4], l[5]);
        bytes32 n67 = _sorted(l[6], l[7]);
        bytes32 n03 = _sorted(n01, n23);
        bytes32 n47 = _sorted(n45, n67);
        root = _sorted(n03, n47);
        proof = new bytes32[](3);
        proof[0] = l[4];
        proof[1] = n67;
        proof[2] = n03;
        leaf = l[5];
    }

    /// 1. Same tree, same proof, same root from 4.4.2 (abi.encodePacked), 4.9.6 and 5.0.2 (assembly)
    ///    and 5.7.0 (Hashes.commutativeKeccak256): the hashing rule never changed.
    function test_1_sameRootAcrossVersions() public pure {
        (bytes32 root, bytes32[] memory proof, bytes32 leaf) = _tree();
        require(MP442.processProof(proof, leaf) == root, "4.4.2");
        require(MP496.processProof(proof, leaf) == root, "4.9.6");
        require(MP502.processProof(proof, leaf) == root, "5.0.2");
        require(MP570.processProof(proof, leaf) == root, "5.7.0");
        require(MP442.verify(proof, root, leaf) && MP570.verify(proof, root, leaf), "verify");
    }

    /// 2. Hashes.commutativeKeccak256 equals keccak256 of the sorted pair, packed or ABI-encoded.
    function test_2_commutativeKeccakEquivalence() public pure {
        bytes32 a = keccak256("a");
        bytes32 b = keccak256("b");
        bytes32 h = Hashes.commutativeKeccak256(a, b);
        require(h == Hashes.commutativeKeccak256(b, a), "commutative");
        (bytes32 lo, bytes32 hi) = a < b ? (a, b) : (b, a);
        require(h == keccak256(abi.encodePacked(lo, hi)), "packed");
        require(h == keccak256(abi.encode(lo, hi)), "encode");
    }

    /// 3. Wrong lengths: 4.9.6 reverts with a string, 5.x with the custom error.
    function test_3_revertStringThenCustomError() public {
        bytes32[] memory proof = new bytes32[](1);
        bytes32[] memory leaves = new bytes32[](1);
        bool[] memory flags = new bool[](0); // 1 + 1 != 0 + 1
        VM.expectRevert(bytes("MerkleProof: invalid multiproof"));
        m.v496(proof, flags, bytes32(0), leaves);
        VM.expectRevert(INVALID_MULTIPROOF);
        m.v502(proof, flags, bytes32(0), leaves);
        VM.expectRevert(INVALID_MULTIPROOF);
        m.v570(proof, flags, bytes32(0), leaves);
    }

    /// 4. All arrays empty: 4.9.6 underflows (Panic 0x11); 5.x reverts with the custom error.
    function test_4_allEmptyPanicThenCustomError() public {
        bytes32[] memory none = new bytes32[](0);
        bool[] memory noFlags = new bool[](0);
        VM.expectRevert(abi.encodeWithSignature("Panic(uint256)", uint256(0x11)));
        m.v496(none, noFlags, bytes32(0), none);
        VM.expectRevert(INVALID_MULTIPROOF);
        m.v502(none, noFlags, bytes32(0), none);
        VM.expectRevert(INVALID_MULTIPROOF);
        m.v570(none, noFlags, bytes32(0), none);
    }

    /// 5. The empty set (no leaf, one proof item equal to the root) verifies in 4.9.6 and in 5.7.0;
    ///    only the documentation changed (NOTE added in 5.1.0).
    function test_5_emptySetVerifiesInBothLines() public view {
        (bytes32 root,,) = _tree();
        bytes32[] memory proof = new bytes32[](1);
        proof[0] = root;
        bytes32[] memory none = new bytes32[](0);
        bool[] memory noFlags = new bool[](0);
        require(m.v496(proof, noFlags, root, none), "4.9.6");
        require(m.v570(proof, noFlags, root, none), "5.7.0");
        require(m.v570Calldata(proof, noFlags, root, none), "5.7.0 calldata");
    }

    /// 6. 5.1+ custom hasher: with the commutative hash it matches the default; with an ordered hash
    ///    only a leaf that is always on the left can be proven (the library NOTE on commutativity).
    function test_6_customHasher() public view {
        (bytes32 root, bytes32[] memory proof, bytes32 leaf) = _tree();
        require(MP570.verify(proof, root, leaf, Hashes.commutativeKeccak256), "commutative hasher");

        bytes32 l0 = keccak256("left");
        bytes32 l1 = keccak256("right");
        bytes32 orderedRoot = _ordered(l0, l1);
        bytes32[] memory p0 = new bytes32[](1);
        p0[0] = l1;
        bytes32[] memory p1 = new bytes32[](1);
        p1[0] = l0;
        require(MP570.verify(p0, orderedRoot, l0, _ordered), "left leaf proven");
        require(!MP570.verify(p1, orderedRoot, l1, _ordered), "right leaf cannot be proven");
    }

    /// 7. A valid two-leaf multiproof verifies identically in 4.9.6 and 5.7.0.
    function test_7_validMultiproofSameInBothLines() public view {
        bytes32[8] memory l = _leaves();
        (bytes32 root,,) = _tree();
        // Prove leaves 6 and 7 (siblings): flags [true, false, false], proof [n45, n03].
        bytes32[] memory leaves = new bytes32[](2);
        leaves[0] = l[6];
        leaves[1] = l[7];
        bytes32[] memory proof = new bytes32[](2);
        proof[0] = _sorted(l[4], l[5]);
        proof[1] = _sorted(_sorted(l[0], l[1]), _sorted(l[2], l[3]));
        bool[] memory flags = new bool[](3);
        flags[0] = true;
        require(m.v496(proof, flags, root, leaves), "4.9.6");
        require(m.v570(proof, flags, root, leaves), "5.7.0");
    }

    /// 8. GHSA-wprv-93r4-jj2p on the smallest tree: root = H(0, x), a two-leaf tree whose other leaf
    ///    is stored unhashed and equals zero. Inputs: one leaf that is not in the tree, proof [x, junk],
    ///    flags [true, false]. scripts/forgery_trace.py prints the loop step by step.
    function _forged(bytes32 leaf)
        internal
        pure
        returns (bytes32[] memory proof, bool[] memory flags, bytes32 root, bytes32[] memory leaves)
    {
        bytes32 x = keccak256("the other child of the root");
        root = _sorted(bytes32(0), x);
        leaves = new bytes32[](1);
        leaves[0] = leaf;
        proof = new bytes32[](2);
        proof[0] = x;
        proof[1] = keccak256("never read");
        flags = new bool[](2);
        flags[0] = true;
    }

    function test_8_forgedMultiproofAcceptedBy483RejectedAfter() public {
        (bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) = _forged(keccak256("not in the tree"));
        require(m.v483(p, f, r, l), "4.8.3 accepts the forged leaf");
        // The leaf never enters the returned root: any other leaf passes as well.
        (,,, bytes32[] memory l2) = _forged(keccak256("another leaf, also not in the tree"));
        require(m.v483(p, f, r, l2), "4.8.3 accepts any leaf");
        VM.expectRevert(bytes("MerkleProof: invalid multiproof"));
        m.v496(p, f, r, l);
        VM.expectRevert(INVALID_MULTIPROOF);
        m.v570(p, f, r, l);
    }
}
