// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {VM, hashPair} from "../src/Common.sol";
import "../src/Cases.sol";

/// Cases 1 to 5: what the leaf commits to.
contract LeafTest {
    address constant ALICE = address(0xA11CE);
    address constant BOB = address(0xB0B);
    address constant EVE = address(0xE7E);

    function single(uint256 a, uint256 b) internal pure returns (bytes32) {
        return keccak256(abi.encode(a, b));
    }

    function twice(bytes memory enc) internal pure returns (bytes32) {
        return keccak256(bytes.concat(keccak256(enc)));
    }

    function p1(bytes32 x) internal pure returns (bytes32[] memory p) {
        p = new bytes32[](1);
        p[0] = x;
    }

    function p2(bytes32 x, bytes32 y) internal pure returns (bytes32[] memory p) {
        p = new bytes32[](2);
        p[0] = x;
        p[1] = y;
    }

    // 1. An inner node is accepted as a leaf when the leaf is one hash of 64 bytes.
    function test_1_innerNodeAcceptedAsSingleHashedLeaf() public {
        bytes32 l0 = single(1, 100);
        bytes32 l1 = single(2, 200);
        bytes32 l2 = single(3, 300);
        bytes32 l3 = single(4, 400);
        bytes32 n01 = hashPair(l0, l1);
        bytes32 n23 = hashPair(l2, l3);
        VoucherSingleHash d = new VoucherSingleHash(hashPair(n01, n23));

        // The two children of n01, sorted, are read back as (voucherId, amount).
        (bytes32 lo, bytes32 hi) = l0 < l1 ? (l0, l1) : (l1, l0);
        VM.prank(EVE);
        d.redeem(uint256(lo), uint256(hi), p1(n23));
        require(d.balanceOf(EVE) == uint256(hi), "forged amount paid");
    }

    function test_1_fix_doubleHashedLeafRejectsInnerNode() public {
        bytes32 l0 = twice(abi.encode(uint256(1), uint256(100)));
        bytes32 l1 = twice(abi.encode(uint256(2), uint256(200)));
        bytes32 l2 = twice(abi.encode(uint256(3), uint256(300)));
        bytes32 l3 = twice(abi.encode(uint256(4), uint256(400)));
        bytes32 n01 = hashPair(l0, l1);
        bytes32 n23 = hashPair(l2, l3);
        VoucherDoubleHash d = new VoucherDoubleHash(hashPair(n01, n23));

        (bytes32 lo, bytes32 hi) = l0 < l1 ? (l0, l1) : (l1, l0);
        VM.prank(EVE);
        VM.expectRevert(bytes("proof"));
        d.redeem(uint256(lo), uint256(hi), p1(n23));

        // The honest claim still works.
        d.redeem(1, 100, p2(l1, n23));
    }

    // 2. Two different (handle, code) pairs pack to the same bytes.
    function test_2_packedCollision() public {
        PackedAllowlist a = new PackedAllowlist(bytes32(0));
        require(a.leafOf("alice", "bob1") == a.leafOf("alic", "ebob1"), "packed leaves collide");
        bytes32 other = a.leafOf("carol", "x");
        PackedAllowlist listed = new PackedAllowlist(hashPair(a.leafOf("alice", "bob1"), other));
        require(listed.isListed("alic", "ebob1", p1(other)), "unlisted pair accepted");

        EncodedAllowlist e = new EncodedAllowlist(bytes32(0));
        require(e.leafOf("alice", "bob1") != e.leafOf("alic", "ebob1"), "abi.encode separates them");
    }

    // 3. A leaf without the account: anyone holding the (public) proof claims it.
    function test_3_anyoneClaimsAnonymousLeaf() public {
        bytes32 la = twice(abi.encode(uint256(0), uint256(100))); // meant for Alice
        bytes32 lb = twice(abi.encode(uint256(1), uint256(200))); // meant for Bob
        AnonymousDrop d = new AnonymousDrop(hashPair(la, lb));
        VM.prank(EVE);
        d.claim(0, 100, p1(lb));
        require(d.balanceOf(EVE) == 100 && d.balanceOf(ALICE) == 0, "Eve took Alice's share");
    }

    function test_3_fix_accountInLeafIsPaid() public {
        bytes32 la = twice(abi.encode(uint256(0), ALICE, uint256(100)));
        bytes32 lb = twice(abi.encode(uint256(1), BOB, uint256(200)));
        BoundDrop d = new BoundDrop(hashPair(la, lb));
        VM.prank(EVE);
        d.claim(0, ALICE, 100, p1(lb)); // Eve can send it, but Alice is paid
        require(d.balanceOf(ALICE) == 100 && d.balanceOf(EVE) == 0, "paid to the leaf's account");
        VM.prank(EVE);
        VM.expectRevert(bytes("claimed"));
        d.claim(0, EVE, 100, p1(lb));
    }

    // 4. The same root on two chains: every leaf is claimable twice.
    function test_4_sameRootReplaysOnAnotherChain() public {
        bytes32 la = twice(abi.encode(uint256(0), ALICE, uint256(100)));
        bytes32 lb = twice(abi.encode(uint256(1), BOB, uint256(200)));
        bytes32 root = hashPair(la, lb);
        VM.chainId(1);
        ChainlessDrop mainnet = new ChainlessDrop(root);
        mainnet.claim(0, ALICE, 100, p1(lb));
        VM.chainId(10);
        ChainlessDrop optimism = new ChainlessDrop(root);
        optimism.claim(0, ALICE, 100, p1(lb));
        require(mainnet.balanceOf(ALICE) + optimism.balanceOf(ALICE) == 200, "paid on both chains");
    }

    function test_4_fix_leafBoundToChainAndContract() public {
        VM.chainId(1);
        // The leaf names the contract, so predict the CREATE address from this contract's nonce.
        uint64 nonce = VM.getNonce(address(this));
        require(nonce > 0 && nonce < 0x80, "single-byte nonce");
        address next = address(
            uint160(uint256(keccak256(abi.encodePacked(bytes1(0xd6), bytes1(0x94), address(this), uint8(nonce)))))
        );
        bytes32 la = twice(abi.encode(uint256(1), next, uint256(0), ALICE, uint256(100)));
        bytes32 lb = twice(abi.encode(uint256(1), next, uint256(1), BOB, uint256(200)));
        bytes32 root = hashPair(la, lb);
        ScopedDrop mainnet = new ScopedDrop(root);
        require(address(mainnet) == next, "address prediction");
        mainnet.claim(0, ALICE, 100, p1(lb));

        VM.chainId(10);
        ScopedDrop optimism = new ScopedDrop(root);
        VM.expectRevert(bytes("proof"));
        optimism.claim(0, ALICE, 100, p1(lb));
    }

    // 5. The claim record is keyed by an index the leaf does not contain.
    function test_5_freeIndexDoubleClaim() public {
        bytes32 la = twice(abi.encode(ALICE, uint256(100)));
        bytes32 lb = twice(abi.encode(BOB, uint256(200)));
        FreeIndexDrop d = new FreeIndexDrop(hashPair(la, lb));
        d.claim(0, ALICE, 100, p1(lb));
        d.claim(1, ALICE, 100, p1(lb)); // same leaf, another index
        d.claim(7, ALICE, 100, p1(lb));
        require(d.balanceOf(ALICE) == 300, "one leaf claimed three times");
    }

    // 5b. Sorted pairs: the proof is the same whatever position the caller claims.
    function test_5_sortedPairsDoNotEncodePosition() public pure {
        bytes32 la = twice(abi.encode(ALICE, uint256(100)));
        bytes32 lb = twice(abi.encode(BOB, uint256(200)));
        // Tree built as [la, lb] or as [lb, la]: same root, same proof for la.
        require(hashPair(la, lb) == hashPair(lb, la), "commutative");
    }
}
