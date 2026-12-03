# eth_getProof: verification

Code behind the article "Reading Ethereum State Without Trusting the RPC - eth_getProof Step by Step".

## Data

- `data/block-26543450.json`: `eth_getBlockByNumber` for block 26,543,450 (2 December 2026, 15:51:59 UTC), from PublicNode (`https://ethereum-rpc.publicnode.com`). The block hash and state root were confirmed with Etherscan's API (`proxy eth_getBlockByNumber`); that answer is stored as `data/etherscan-block-26543450.json` and is the trusted anchor `verify_weth.py` reads.
- `data/getproof-weth-26543450.json`: `eth_getProof` for WETH9 (`0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2`), keys `0x2` (`decimals`), `keccak256(abi.encode(0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc, 3))` (`balanceOf` of the Uniswap V2 USDC/WETH pair) and `0x5` (empty), at the same block, from PublicNode.

No script contacts the network.

## Python (standard library only)

- `mpt.py`: Keccak-256, RLP and Merkle Patricia proof verification (inclusion and absence). `python3 -I mpt.py --self-test` runs 19 checks (EIP-1186 constants, go-ethereum's known trie roots, absence cases, rejections).
- `verify_weth.py`: the article's worked example, 11 checks. Output in `verify_weth_output.txt`.
- `gen_test.py`: writes `test/StateReader.t.sol` from the stored answers (header RLP, proofs) and builds the fake storage trie used by test 7.

```bash
python3 -I mpt.py --self-test
python3 -I verify_weth.py
python3 -I gen_test.py
```

## Solidity (Foundry, offline)

- `src/StateReader.sol`: `StateReader` (anchor with `Blockhash`, header check, account and storage proofs with `TrieProof`) and `NaiveStorageReader` (storage root taken from the caller). Example code, not audited.
- `src/vendor/oz-v5.7.0/`: verbatim copies of OpenZeppelin Contracts v5.7.0 (commit `cab19933c33c2ad1d4c7a84864a3601dddfd16f3`) `TrieProof`, `RLP`, `Bytes`, `Memory`, `Panic`, `Math`, `SafeCast`, `Accumulators`, `Blockhash`.
- `test/StateReader.t.sol`: 8 tests. Output in `forge_test_output.txt` (solc 0.8.28, EVM Prague, Foundry 1.5.0).

```bash
forge test -vv --offline
```

## Which claim depends on what

| Claim in the article | Check |
|---|---|
| Header hash equals the hash from the second provider; both report the same state root; state root is field index 3 | `verify_weth.py`, step 1 |
| Account proof: 9 nodes, nonce 1, balance, storage root, code hash | step 2 |
| `decimals` = 18, `balanceOf[pair]`, slot 5 absent | step 3 |
| Unhashed key and wrong root rejected | step 4 |
| On-chain reader reads the same values | `test_1`, `test_2` |
| `TrieProof` cannot prove the empty slot | `test_3` |
| Mapping slot without the second hash fails | `test_4` |
| A changed header is rejected | `test_5` |
| `Blockhash` returns zero outside the window | `test_6` |
| Caller-chosen storage root accepts a forgery; the chained reader rejects it | `test_7`, `test_8` |
