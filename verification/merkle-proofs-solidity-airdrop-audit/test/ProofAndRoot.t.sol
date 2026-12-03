// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {VM, hashPair} from "../src/Common.sol";
import "../src/Cases.sol";
import {MerkleProof as MerkleProofV483} from "../src/vendor/oz-v4.8.3/MerkleProof.sol";
import {MerkleProof as MerkleProofV496} from "../src/vendor/oz-v4.9.6/MerkleProof.sol";
import {MerkleProof as MerkleProofV570} from "../src/vendor/oz-v5.7.0/MerkleProof.sol";

/// Library calls behind external functions, so a revert can be caught by expectRevert.
contract Verifiers {
    function v483(bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) external pure returns (bool) {
        return MerkleProofV483.multiProofVerify(p, f, r, l);
    }

    function v496(bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) external pure returns (bool) {
        return MerkleProofV496.multiProofVerify(p, f, r, l);
    }

    function v570(bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) external pure returns (bool) {
        return MerkleProofV570.multiProofVerify(p, f, r, l);
    }
}

/// Cases 6 to 9: multiproofs, the library version, claim records and roots.
contract ProofAndRootTest {
    address constant ALICE = address(0xA11CE);
    address constant BOB = address(0xB0B);
    address constant EVE = address(0xE7E);

    function twice(bytes memory enc) internal pure returns (bytes32) {
        return keccak256(bytes.concat(keccak256(enc)));
    }

    function p1(bytes32 x) internal pure returns (bytes32[] memory p) {
        p = new bytes32[](1);
        p[0] = x;
    }

    // 6. An empty multiproof is valid: the library returns proof[0].
    function test_6_emptyMultiproofEarnsFee() public {
        bytes32 la = twice(abi.encode(uint256(0), ALICE, uint256(100)));
        bytes32 lb = twice(abi.encode(uint256(1), BOB, uint256(200)));
        bytes32 root = hashPair(la, lb);
        KeeperBatch k = new KeeperBatch(root, false);
        bool[] memory noFlags = new bool[](0);
        bytes32[] memory noLeaves = new bytes32[](0);
        VM.prank(EVE);
        k.settle(p1(root), noFlags, noLeaves);
        VM.prank(EVE);
        k.settle(p1(root), noFlags, noLeaves);
        require(k.balanceOf(EVE) == 2 ether, "fee paid twice for nothing");
    }

    function test_6_fix_rejectEmptyBatch() public {
        bytes32 la = twice(abi.encode(uint256(0), ALICE, uint256(100)));
        bytes32 lb = twice(abi.encode(uint256(1), BOB, uint256(200)));
        bytes32 root = hashPair(la, lb);
        KeeperBatch k = new KeeperBatch(root, true);
        VM.expectRevert(bytes("empty batch"));
        k.settle(p1(root), new bool[](0), new bytes32[](0));
    }

    // 7. GHSA-wprv-93r4-jj2p: a tree with a zero node at depth 1 proves any leaf in 4.7.0 to 4.9.1.
    function _forgedMultiproof()
        internal
        pure
        returns (bytes32[] memory proof, bool[] memory flags, bytes32 root, bytes32[] memory leaves)
    {
        bytes32 x = keccak256("the other child of the root");
        root = hashPair(bytes32(0), x); // two-leaf tree, one leaf stored unhashed and equal to zero
        leaves = new bytes32[](1);
        leaves[0] = keccak256("a leaf that is not in the tree");
        proof = new bytes32[](2);
        proof[0] = x;
        proof[1] = keccak256("never read"); // 1 leaf + 2 proof items - 1 = 2 flags: the length check passes
        flags = new bool[](2);
        flags[0] = true; // reads hashes[0] before it is written: zero
        flags[1] = false; // hashes[1], also unwritten (zero), paired with proof[0]
    }

    function test_7_v483_acceptsForgedLeaf() public {
        Verifiers v = new Verifiers();
        (bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) = _forgedMultiproof();
        require(v.v483(p, f, r, l), "4.8.3 accepts a leaf outside the tree");
    }

    function test_7_v496_rejectsForgedLeaf() public {
        Verifiers v = new Verifiers();
        (bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) = _forgedMultiproof();
        VM.expectRevert(bytes("MerkleProof: invalid multiproof"));
        v.v496(p, f, r, l);
    }

    function test_7_v570_rejectsForgedLeaf() public {
        Verifiers v = new Verifiers();
        (bytes32[] memory p, bool[] memory f, bytes32 r, bytes32[] memory l) = _forgedMultiproof();
        VM.expectRevert(MerkleProofV570.MerkleProofInvalidMultiproof.selector);
        v.v570(p, f, r, l);
    }

    // 8. A root update reopens every claim (model of KarmaAirdrop before commit ebbf84b).
    function _rootFor(address who) internal pure returns (bytes32 root, bytes32 sibling) {
        bytes32 la = twice(abi.encode(uint256(0), who, uint256(100)));
        sibling = twice(abi.encode(uint256(1), BOB, uint256(200)));
        root = hashPair(la, sibling);
    }

    function test_8_doubleClaimAcrossRootUpdate() public {
        EpochDrop d = new EpochDrop(false);
        (bytes32 root1, bytes32 sib) = _rootFor(ALICE);
        d.setMerkleRoot(root1);

        d.setPaused(true); // the owner pauses to migrate; Alice is listed again in root 2
        VM.prank(ALICE);
        d.claim(0, ALICE, 100, p1(sib)); // claim() has no pause guard
        d.setMerkleRoot(root1); // same allocation, new epoch, empty claim record
        d.setPaused(false);
        VM.prank(ALICE);
        d.claim(0, ALICE, 100, p1(sib));
        require(d.balanceOf(ALICE) == 200, "claimed under both roots");
    }

    function test_8_fix_pauseGuardOnClaim() public {
        EpochDrop d = new EpochDrop(true);
        (bytes32 root1, bytes32 sib) = _rootFor(ALICE);
        d.setMerkleRoot(root1);
        d.setPaused(true);
        VM.prank(ALICE);
        VM.expectRevert(bytes("paused"));
        d.claim(0, ALICE, 100, p1(sib));
        d.setMerkleRoot(root1);
        d.setPaused(false);
        VM.prank(ALICE);
        d.claim(0, ALICE, 100, p1(sib));
        require(d.balanceOf(ALICE) == 100, "one claim");
    }

    // 9. A zero committed root makes every unproven message acceptable (Nomad, August 2022).
    function test_9_zeroRootProcessesUnprovenMessage() public {
        ZeroRootReplica r = new ZeroRootReplica(false);
        r.initialize(bytes32(0));
        require(r.process("send 100 WBTC to Eve"), "never proven, still processed");
    }

    function test_9_fix_rejectZeroRoot() public {
        ZeroRootReplica r = new ZeroRootReplica(true);
        VM.expectRevert(bytes("zero root"));
        r.initialize(bytes32(0));
        r.initialize(keccak256("a real root"));
        VM.expectRevert(bytes("not proven"));
        r.process("send 100 WBTC to Eve");
    }
}
