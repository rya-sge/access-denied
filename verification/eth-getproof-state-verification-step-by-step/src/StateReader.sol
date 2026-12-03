// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {TrieProof} from "./vendor/oz-v5.7.0/utils/cryptography/TrieProof.sol";
import {RLP} from "./vendor/oz-v5.7.0/utils/RLP.sol";
import {Memory} from "./vendor/oz-v5.7.0/utils/Memory.sol";
import {Blockhash} from "./vendor/oz-v5.7.0/utils/Blockhash.sol";

/// Reads one storage slot of one account at a past block, trusting only the chain's own block hash.
/// Example code for an article; not audited.
contract StateReader {
    using RLP for bytes;
    using RLP for Memory.Slice;

    error UnknownBlock(uint256 number);
    error HeaderMismatch(bytes32 expected, bytes32 actual);
    error BadAccount(uint256 fields);

    function readSlot(
        uint256 blockNumber,
        bytes calldata header,
        address account,
        bytes[] calldata accountProof,
        bytes32 slot,
        bytes[] calldata storageProof
    ) external view returns (uint256) {
        // 1. Trust anchor: the chain's own hash of that block (BLOCKHASH or the EIP-2935 history).
        bytes32 trusted = Blockhash.blockHash(blockNumber);
        if (trusted == bytes32(0)) revert UnknownBlock(blockNumber);
        bytes32 actual = keccak256(header);
        if (actual != trusted) revert HeaderMismatch(trusted, actual);
        bytes32 stateRoot = header.decodeList()[3].readBytes32();

        // 2. Account proof along keccak256(address); the account is [nonce, balance, storageRoot, codeHash].
        bytes memory acct = TrieProof.traverse(stateRoot, abi.encodePacked(keccak256(abi.encodePacked(account))), accountProof);
        Memory.Slice[] memory fields = acct.decodeList();
        if (fields.length != 4) revert BadAccount(fields.length);
        bytes32 storageRoot = fields[2].readBytes32();

        // 3. Storage proof from the proven storageRoot, along keccak256(slot).
        bytes memory value = TrieProof.traverse(storageRoot, abi.encodePacked(keccak256(abi.encode(slot))), storageProof);
        return value.decodeUint256();
    }
}

/// The same reader with two common mistakes: the storage root comes from the caller, and the anchor is skipped.
contract NaiveStorageReader {
    using RLP for bytes;

    function readSlot(bytes32 storageRoot, bytes32 slot, bytes[] calldata storageProof) external pure returns (uint256) {
        bytes memory value = TrieProof.traverse(storageRoot, abi.encodePacked(keccak256(abi.encode(slot))), storageProof);
        return value.decodeUint256();
    }
}
