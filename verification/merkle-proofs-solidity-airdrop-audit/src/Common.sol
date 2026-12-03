// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

/// Test contracts for an article. Not audited. Do not deploy.

/// Minimal cheatcode interface, so the project needs no forge-std.
interface Vm {
    function prank(address who) external;
    function chainId(uint256 newChainId) external;
    function expectRevert() external;
    function getNonce(address account) external view returns (uint64);
    function expectRevert(bytes calldata reason) external;
    function expectRevert(bytes4 selector) external;
}

Vm constant VM = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));

/// Sorted-pair hashing, the rule OpenZeppelin's MerkleProof uses for every inner node.
function hashPair(bytes32 a, bytes32 b) pure returns (bytes32) {
    return a < b ? keccak256(abi.encode(a, b)) : keccak256(abi.encode(b, a));
}

/// A minimal token ledger: distributors credit balances instead of moving a real ERC-20.
abstract contract Ledger {
    mapping(address => uint256) public balanceOf;

    function _pay(address to, uint256 amount) internal {
        balanceOf[to] += amount;
    }
}
