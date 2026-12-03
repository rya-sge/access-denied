// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// Expected NOT to compile: a `pure` function calling a 5.1+ custom-hasher twin, which is `view`.
/// Built on its own (forge build negative/PureCaller.sol); not part of the test suite.

import {MerkleProof} from "../src/vendor/oz-v5.7.0/MerkleProof.sol";
import {Hashes} from "../src/vendor/oz-v5.7.0/Hashes.sol";

contract PureCaller {
    function check(bytes32[] memory proof, bytes32 root, bytes32 leaf) external pure returns (bool) {
        return MerkleProof.verify(proof, root, leaf, Hashes.commutativeKeccak256);
    }
}
