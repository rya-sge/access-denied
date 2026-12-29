---
layout: post
title: Solidity ABI Encoding – Overview
date: 2025-07-29
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solidity ethereum blockchain
tags: abiencode encodePacked encodeWithSignature ABI
description: This article presents the differences between abi.encode, abi.encodePacked, and abi.encodeWithSignature in Solidity. Use cases, examples, and security tips.
image: /assets/article/blockchain/solidity/2025-07-29-solidity-abi-encoding-overview-mindmap.png
isMath: 
isMermaid: true
---

In Solidity, **ABI encoding** turns values into bytes for low-level interactions such as function calls, hashing, or interacting with other contracts.

Solidity provides three commonly used encoding functions:

- `abi.encode(...)`
- `abi.encodePacked(...)`
- `abi.encodeWithSignature(...)`

Each serves a specific purpose, and the choice matters for **security** as well as for functionality: the packed encoding can make two different inputs produce the same hash.



[TOC]

## What you need to know first

The comparison below assumes a few Solidity and EVM mechanisms that it uses without explaining.

- **Calldata and function selectors**: a call to a contract carries calldata whose first 4 bytes, the function selector, are the first 4 bytes of `keccak256` of the canonical signature such as `"transfer(address,uint256)"`. The ABI-encoded arguments follow, which is exactly what `abi.encodeWithSignature` and `abi.encodeWithSelector` build.
- **Static and dynamic types in the standard ABI**: a static value such as `uint256`, `address` or `bytes32` fills one 32-byte word. A dynamic value such as `bytes`, `string` or `T[]` is replaced in place by an offset, and its length and content are written further on; that length prefix is what `abi.encodePacked` drops.
- **Hashing an encoding**: contracts hash encoded data with `keccak256` to build identifiers, mapping keys and signed messages. A collision in this article does not break `keccak256` itself: two different argument lists produce the same bytes before hashing, so they get the same hash.
- **Signed messages and `ecrecover`**: a contract that checks an [ECDSA]({{site.url_complet}}/2024/10/23/ecdsa-overview/) signature recomputes the hash of the signed fields and recovers the signer from it. If two different sets of fields encode to the same bytes, one signature is accepted for both.
- **EIP-712 typed data**: [EIP-712](https://eips.ethereum.org/EIPS/eip-712) defines how to hash structured data for off-chain signing, combining a domain separator with a struct hash. The struct hash is built with `abi.encode` over the type hash and the fields, with dynamic fields hashed first, which avoids the packed-mode ambiguity.
- **Low-level `call`**: `address.call(data)` sends raw calldata and returns `(bool success, bytes memory returnData)` instead of reverting on failure. A call to an address with no code also returns `success = true`, so the caller has to check the result and, where it matters, that the target is a contract.



## Summary Table

The table compares the three functions on what they encode, the size of their output, their typical use and their main security property.

| Function                       | Encodes?       | Output Size | Use For                                       | Use                                                       | Security Notes                |
| ------------------------------ | -------------- | ----------- | --------------------------------------------- | --------------------------------------------------------- | ----------------------------- |
| `abi.encode(...)`              | Standard ABI   | Larger      | <br />Hashing, Calldata, cross-contract calls | Data integrity matters, with variable-length arguments | Safe and precise              |
| `abi.encodePacked(...)`        | Tightly Packed | Smaller     | Hashing, gas efficiency                       | Gas optimization, fixed-length arguments                  | ⚠️ Risk of hash collisions     |
| `abi.encodeWithSignature(...)` | ABI + selector | Normal      | Low-level contract calls                      |                                                           | Safe if signature is accurate |

## `abi.encode(...)`

### What It Does:

`abi.encode(...)` encodes data according to the Ethereum ABI (Application Binary Interface). This format is used when calling functions, returning data, or interacting with contracts in a standard way.

Each argument gets padded to a fixed 32-byte size, reducing the risk of ambiguity between arguments.

### Characteristics:

- **Returns**: Dynamic `bytes` array
- **Includes**: Padding of each parameter to 32 bytes, plus offsets and lengths for dynamic types. The encoding carries no type information, so the decoder must already know the types
- **Use Case**: When interacting with other contracts or building calldata manually

### Example:

```solidity
bytes memory encodedData = abi.encode(uint256(1), address(0x123...));
```

### Safe To Use?

 Yes. It’s safe and standard. Since it uses padding and follows ABI spec strictly, there's **no ambiguity** in the data.

------

## `abi.encodePacked(...)`

Documentation: [docs.soliditylang.org - Non-standard Packed Mode](https://docs.soliditylang.org/en/develop/abi-spec.html#non-standard-packed-mode)

Through `abi.encodePacked()`, Solidity supports a non-standard packed mode where:

- types shorter than 32 bytes are concatenated directly, without padding or sign extension
- dynamic types are encoded in-place and without the length.
- array elements are padded, but still encoded in-place

Furthermore, structs as well as nested arrays are not supported.

### What It Does:

`abi.encodePacked(...)` creates a **tightly packed** version of the encoded data. It drops most of the padding and the offsets and lengths of dynamic types, resulting in a smaller byte array.

### Characteristics:

- **Returns**: `bytes` array (tightly packed)
- **Use Case**: Primarily for hashing (e.g. in `keccak256(...)`)
- **Gas Efficient**: Yes, due to reduced size

### Example:

```solidity
bytes memory packedData = abi.encodePacked("hello", uint256(123));
```

### Security Risk: Hash Collisions

In general, the encoding is ambiguous as soon as there are two dynamically-sized elements, because of the missing length field.

If you use `keccak256(abi.encodePacked(a, b))` and both `a` and `b` are dynamic types, it is easy to craft collisions in the hash value by moving parts of `a` into `b` and vice-versa. More specifically, `abi.encodePacked("a", "bc") == abi.encodePacked("ab", "c")`. 

If you use `abi.encodePacked` for signatures, authentication or data integrity, make sure to always use the same types and check that **at most one** of them is dynamic. Unless there is a compelling reason, `abi.encode` should be preferred.

See also [Nethermind - Understanding Hash Collisions: abi.encodePacked in Solidity](https://www.nethermind.io/blog/understanding-hash-collisions-abi-encodepacked-in-solidity)

#### Dynamic types in Solidity

Here is a list of dynamic types:

1. **`bytes`** (dynamically sized byte array)
2. **`string`** (UTF-8 encoded, dynamically sized)
3. **`T[]` dynamic arrays** (for any type `T`, including nested dynamic arrays like `uint[][]`)
4. **`mapping`** is not an ABI type at all: it can only live in storage and cannot be passed to `abi.encode` or `abi.encodePacked`, so it is listed here only to rule it out
5. **`structs` containing any of the above dynamic types**

*Note: `bytes1`…`bytes32` and fixed-size arrays are **static types** and do not pose this specific risk.*

#### Example:

Another example from [aderyn](https://github.com/Cyfrin/aderyn/blob/aderyn-v0.5.8/aderyn_core/src/detect/high/abi_encode_packed_hash_collision.rs): 

```text
abi.encodePacked(0x123,0x456) => 0x123456 => abi.encodePacked(0x1,0x23456)

but abi.encode(0x123,0x456) => 0x0...1230...456
```



`abi.encodePacked("a", "bc") == abi.encodePacked("ab", "c")`

This becomes dangerous if you're using such hashes as **unique identifiers**, **nonces**, or **keys in mappings**.

#### Remediation

 When passing the result to a hash function such as `keccak256()` with dynamic types as input, use `abi.encode()`  instead

`abi.encode()`  will pad items to 32 bytes, preventing hash collisions: 

#### Known exploit

The snippet below is Rust, not Solidity, and does not call `abi.encodePacked`: it concatenates the fields with `format!` before hashing them, which has the same ambiguity because nothing separates one field from the next.

```rust
fn permit (& mut self, public_key: String, signature: String,
owner: Key, spender: Key, value: U256, deadline: u64,) {
//..
//..
let data : String = format! (
" {}{}{}{}{}{} ",
permit_type_hash, owner, spender, value, nonce, deadline);

let hash : [ u8 ; 32] = keccak256 ( data . as_bytes ());
//..
//..
}
```

See also [Understanding Hash Collisions: abi.encodePacked in Solidity](https://www.nethermind.io/blog/understanding-hash-collisions-abi-encodepacked-in-solidity)

#### Static analyser - Detector

Several static analyzers have a dedicated detector that flags a risky use of `abi.encodePacked` inside a contract.

##### Slither

[crytic/slither](https://github.com/crytic/slither)

See [Slither - #abi-encodePacked-collision](https://github.com/crytic/slither/wiki/Detector-Documentation#abi-encodePacked-collision) and [Slither - Encode_packed.py](https://github.com/crytic/slither/blob/master/slither/detectors/operations/encode_packed.py)

```python
def _detect_abi_encodePacked_collision(contract: Contract):
    """
    Args:
        contract (Contract)
    Returns:
        list((Function), (list (Node)))
    """
    ret = []
    # pylint: disable=too-many-nested-blocks
    for f in contract.functions_and_modifiers_declared:
        for ir in f.solidity_calls:
            if ir.function == SolidityFunction("abi.encodePacked()"):
                dynamic_type_count = 0
                for arg in ir.arguments:
                    if is_tainted(arg, contract) and _is_dynamic_type(arg):
                        dynamic_type_count += 1
                    elif dynamic_type_count > 1:
                        ret.append((f, ir.node))
                        dynamic_type_count = 0
                    else:
                        dynamic_type_count = 0
                if dynamic_type_count > 1:
                    ret.append((f, ir.node))
    return ret
```



##### Aderyn

[Cyfrin/aderyn](https://github.com/Cyfrin/aderyn)

Aderyn has a detector to check if `encodePacked` is used with a dynamic type such as: `string`, an array `[]` or `bytes`.

See [Cyfrin/aderyn - abi_encode_packed_hash_collision.rs](https://github.com/Cyfrin/aderyn/blob/aderyn-v0.5.8/aderyn_core/src/detect/high/abi_encode_packed_hash_collision.rs)

```rust
 if member_access.member_name == "encodePacked" {
                let mut count = 0;
                let argument_types = member_access.argument_types.as_ref().unwrap();
                for argument_type in argument_types {
                    if argument_type.type_string.as_ref().unwrap().contains("bytes ")
                        || argument_type.type_string.as_ref().unwrap().contains("[]")
                        || argument_type.type_string.as_ref().unwrap().contains("string")
                    {
                        count += 1;
                    }
                }
                if count > 1 {
                    capture!(self, context, member_access);
                }
            }
```



------

## `abi.encodeWithSignature(...)`

### What It Does:

This is a shortcut to encode a function call's signature and arguments.

### Characteristics:

- **Input**: Function signature as a string + parameters
- **Returns**: Calldata (bytes) ready to be sent to another contract

### Example:

```solidity
bytes memory data = abi.encodeWithSignature("transfer(address,uint256)", recipient, amount);
(bool success, ) = tokenAddress.call(data);
```

It’s equivalent to:

```solidity
abi.encodeWithSelector(bytes4(keccak256("transfer(address,uint256)")), recipient, amount);
```

### Safe To Use?

 Yes, **but**:

- You must make sure the function signature string is **correctly spelled and formatted**.
- **Does not check that the target contract has that function**. You’re sending raw bytes to a low-level `call`.

------

## Final Security Recommendations

1. **Avoid hash collisions**: When using `abi.encodePacked` with `keccak256`, don't mix variable-length types (e.g., `string`, `bytes`) in a way that could lead to ambiguity.
2. **Don’t use `abi.encodePacked` to simulate structured data**. If in doubt, use `abi.encode`.
3. **For off-chain signing**: Prefer `abi.encode` with `EIP-712` for typed structured data.
4. **Always validate success of `.call(...)`** when using `abi.encodeWithSignature`.

------

## Conclusion

Solidity's three encoding functions call contracts, hash data and build signed messages, and they differ in how much structure they keep in the output:

- **`abi.encode`** pads every argument to 32 bytes and writes offsets and lengths for dynamic types, so its output is unambiguous; it is the default for hashing, calldata and cross-contract calls.
- **`abi.encodePacked`** concatenates values without padding and drops the length of dynamic types. Its output is smaller, but with two or more dynamic arguments different inputs give the same bytes, as `("a", "bc")` and `("ab", "c")` do, and therefore the same `keccak256` hash. That breaks hashes used as unique identifiers, nonces, mapping keys or signed messages.
- **The remediation** is `abi.encode` whenever dynamic types are hashed; `abi.encodePacked` stays acceptable for signatures or integrity checks only with fixed argument types and at most one dynamic argument. For off-chain signing, the article recommends EIP-712, whose struct hash is built with `abi.encode`.
- **The ambiguity is not specific to Solidity**: the Rust `permit` snippet concatenates its fields with `format!` before hashing and has the same flaw, because nothing separates one field from the next.
- **`abi.encodeWithSignature`** prepends the selector of a signature string to the ABI-encoded arguments, like `abi.encodeWithSelector` with `bytes4(keccak256(signature))`. It checks neither the spelling of the signature nor that the target has the function, so the success flag of the low-level `call` must be checked.
- **Slither and Aderyn** both ship a detector for `abi.encodePacked` calls with more than one dynamic argument. In the code quoted here, Slither reports only two or more adjacent dynamic arguments that carry tainted data, while Aderyn counts dynamic arguments anywhere in the call.

For signature verification, unique identifiers and low-level calls, the encoding choice decides whether one hash or one signature can match two different inputs.

The diagram summarises which function fits each use and what a wrong choice leads to.

```mermaid
flowchart TD
    Q{"What is the encoding for?"}
    Q -->|"calldata for a low-level call"| W["abi.encodeWithSignature: selector + ABI arguments"]
    W --> WC["Check the signature string and the call's success flag"]
    Q -->|"hashing an identifier or a message"| D{"More than one dynamic argument?"}
    D -->|"yes"| E["abi.encode: 32-byte padding, lengths kept"]
    D -->|"no, fixed types"| P["abi.encodePacked acceptable: smaller output"]
    D -.->|"packed anyway"| C["Collision: ('a', 'bc') and ('ab', 'c') give one hash"]
    C --> S["Flagged by the Slither and Aderyn detectors"]
    Q -->|"off-chain signature"| T["EIP-712 struct hash built with abi.encode"]
```

The mindmap below summarizes the article.

![Mindmap of Solidity ABI encoding covering abi.encode and its padding, abi.encodePacked and its collision risk with dynamic types, abi.encodeWithSignature and the selector, the security advice and the Slither and Aderyn detectors]({{site.url_complet}}/assets/article/blockchain/solidity/2025-07-29-solidity-abi-encoding-overview-mindmap.png)

## Annex

### Key Terms

The table defines the encoding, ABI and tooling terms used in the article.

| Term | Definition |
|------|------------|
| **ABI (Application Binary Interface)** | The standard that defines how function calls, arguments and return values are encoded as bytes when contracts are called or return data. |
| **Calldata** | The byte payload sent with a call to a contract: the function selector followed by the ABI-encoded arguments. |
| **Function signature** | The function name and its argument types without spaces, such as `transfer(address,uint256)`, from which the selector is derived. |
| **Function selector** | The first 4 bytes of `keccak256` of the function signature, which tells the called contract which function to run. |
| **Padding** | Filling each encoded value up to 32 bytes, which `abi.encode` does and `abi.encodePacked` skips for types shorter than 32 bytes. |
| **Static type** | A type with a fixed encoded size, such as `uint256`, `address` or `bytes1` to `bytes32`, which does not create the packed-mode collision risk. |
| **Dynamic type** | A type whose size is known only at run time, such as `bytes`, `string` or `T[]`, whose length the standard ABI writes and packed mode omits. |
| **`abi.encode`** | The Solidity function that encodes its arguments in the standard ABI format, with 32-byte padding, and so gives an unambiguous result. |
| **`abi.encodePacked`** | The Solidity function for the non-standard packed mode, which concatenates values without padding or length fields and does not support structs or nested arrays. |
| **`abi.encodeWithSignature`** | The Solidity function that prepends the selector of a given signature string to the ABI-encoded arguments, producing calldata for a low-level call. |
| **`abi.encodeWithSelector`** | The equivalent of `abi.encodeWithSignature` that takes the 4-byte selector directly instead of the signature string. |
| **Hash collision (packed encoding)** | Two different argument lists that `abi.encodePacked` turns into the same bytes, so `keccak256` returns the same hash, as with `("a", "bc")` and `("ab", "c")`. |
| **EIP-712** | The Ethereum standard for hashing and signing typed structured data, recommended over packed encoding for off-chain signatures. |
| **Low-level call** | A call made with `address.call(data)`, which sends raw calldata, does not check that the target has the function and returns a success flag to validate. |
| **Slither** | A static analyser for Solidity whose `abi-encodePacked-collision` detector flags `abi.encodePacked` calls with two or more adjacent dynamic arguments that carry tainted data. |
| **Aderyn** | A static analyser for Solidity from Cyfrin with a detector for `encodePacked` calls taking more than one `string`, `bytes` or array argument. |

## Frequently Asked Questions

**Q: Why does `abi.encodePacked("a", "bc")` give the same bytes as `abi.encodePacked("ab", "c")`?**

Packed mode writes a `string` in place and without its length, so both calls produce the three bytes `abc`. Nothing in the output records where the first argument ends, and `keccak256` of the two encodings is therefore the same. `abi.encode` writes an offset and a length for each string and pads the content to 32 bytes, so the two argument lists encode differently.

**Q: When is `abi.encodePacked` still acceptable for hashing?**

When the argument types are always the same and at most one of them is dynamic. With a single dynamic argument there is no second variable-length field into which bytes can be moved. Types such as `bytes1` to `bytes32` and fixed-size arrays are static and do not create this risk. Unless there is a reason to save the bytes, the article recommends `abi.encode`.

**Q: What is the difference between `abi.encodeWithSignature` and `abi.encodeWithSelector`?**

They produce the same calldata. `abi.encodeWithSignature` takes the signature string, such as `"transfer(address,uint256)"`, and derives the selector from it; `abi.encodeWithSelector` takes the 4-byte selector directly, for example `bytes4(keccak256("transfer(address,uint256)"))`.

**Q: Why is a successful low-level call built with `abi.encodeWithSignature` not proof that the intended function ran?**

Three things can go wrong without a revert:

- a misspelt or badly formatted signature string gives a different selector, and the encoding function does not check it;
- `abi.encodeWithSignature` does not check that the target contract has that function;
- `address.call` returns a success flag instead of reverting, and a call to an address with no code also returns `success = true`.

The caller has to check the returned flag and, where it matters, that the target is a contract.

**Q: Why does EIP-712 avoid the packed-mode ambiguity?**

EIP-712 builds the struct hash with `abi.encode` over the type hash and the fields, and hashes the dynamic fields first. Every field then occupies a fixed 32-byte word, so moving bytes from one field to the next changes the encoding, and one signature cannot be accepted for two different sets of fields.

**Q: How do the Slither and Aderyn detectors shown in the article differ?**

Both count the dynamic arguments of an `abi.encodePacked` call and report the call when the count exceeds one:

- the Slither code counts only arguments that are tainted and dynamic, and resets the count when a non-dynamic argument comes between them;
- the Aderyn code counts every argument whose type string contains `bytes `, `[]` or `string`, wherever it sits in the call.

## Gaps

The points below are open in the article or in what it cites, and are worth checking before relying on it.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| The `abi.encode` example uses `address(0x123...)`, a placeholder that does not compile. | A reader who copies it gets a compiler error. | Replace it with a full 20-byte address literal and compile it. |
| The Aderyn example packs the number literals `0x123` and `0x456`. The compiler rejects a number literal in `abi.encodePacked` with error 7279, "Cannot perform packed encoding for a literal. Please convert it to an explicit type first." (string literals such as `"a"` are accepted). Typed values would not give `0x123456` either: the smallest type that holds `0x123` is two bytes wide, so `uint16(0x123)` packs as `0x0123`. | The example shows the idea, not what the compiler produces. | The comment in [Aderyn's abi_encode_packed_hash_collision.rs at v0.5.8](https://github.com/Cyfrin/aderyn/blob/aderyn-v0.5.8/aderyn_core/src/detect/high/abi_encode_packed_hash_collision.rs) and the [Solidity packed mode documentation](https://docs.soliditylang.org/en/develop/abi-spec.html#non-standard-packed-mode). |
| The "Known exploit" Rust snippet does not name the project, the incident or its date. It is the snippet of the Nethermind post (2024-10-01), which credits it to a Solodit entry for the Rengo Labs Uniswap Core-Router on Casper: an audit finding, not a reported exploit. | The heading "Known exploit" suggests an incident with losses, which the source does not describe. | [Nethermind, Understanding Hash Collisions: abi.encodePacked in Solidity](https://www.nethermind.io/blog/understanding-hash-collisions-abi-encodepacked-in-solidity), section "Example of a Hash Collision bug in a real-world smart contract", and the Solodit entry it names. |
| The Slither code shown resets its count on a non-dynamic argument, so it reports adjacent dynamic arguments only, while Aderyn counts them anywhere in the call; the article does not say whether a static value between two dynamic ones removes the ambiguity. | The two tools can disagree on the same call, and the article does not say which result is right. | [Slither's encode_packed.py](https://github.com/crytic/slither/blob/master/slither/detectors/operations/encode_packed.py) and the [Slither detector documentation](https://github.com/crytic/slither/wiki/Detector-Documentation#abi-encodePacked-collision). |
| The Slither links point to the `master` branch and the Solidity documentation link to the `develop` version, not to a fixed release. | The quoted detector code and the documented packed-mode rules can change after the article was written. | Pin both to a release tag, as the Aderyn link is pinned to v0.5.8. |
| The summary table's ratings ("Larger", "Normal", "Safe and precise") are qualitative, and the "Use" cell of `abi.encodeWithSignature` is empty. | The table gives no figure a reader can check. | The [RareSkills article on ABI encoding](https://rareskills.io/post/abi-encoding) for the byte layouts. |
| Three references (the Cyfrin glossary, the 0xScourgedev article and RareSkills) are not cited in the body. | It is unclear which statements, if any, come from them. | [Cyfrin, ABI Encode](https://www.cyfrin.io/glossary/abi-encode-solidity-code-example), [0xScourgedev, Deep Dive into abi.encode](https://medium.com/@scourgedev/deep-dive-into-abi-encode-types-padding-and-disassembly-84472f1b4543), [RareSkills, Understanding ABI encoding](https://rareskills.io/post/abi-encoding). |
| The prerequisites (selector derivation, static and dynamic types, `ecrecover`, the EIP-712 struct hash, a call to an address with no code returning `true`) recall general knowledge rather than a cited source. | Background stated without a source should be checked once. | The [Solidity ABI specification](https://docs.soliditylang.org/en/develop/abi-spec.html#non-standard-packed-mode) and [EIP-712](https://eips.ethereum.org/EIPS/eip-712). |

## References

### Solidity and standards

- [docs.soliditylang.org - Non-standard Packed Mode](https://docs.soliditylang.org/en/develop/abi-spec.html#non-standard-packed-mode)
- Solidity compiler, [`TypeChecker.cpp`](https://github.com/argotorg/solidity/blob/develop/libsolidity/analysis/TypeChecker.cpp), error 7279 for packed encoding of a number literal, undated (`develop` branch), accessed 2026-12-29
- [EIP-712: Typed structured data hashing and signing](https://eips.ethereum.org/EIPS/eip-712)

### Articles

- [Nethermind - Understanding Hash Collisions: abi.encodePacked in Solidity](https://www.nethermind.io/blog/understanding-hash-collisions-abi-encodepacked-in-solidity), 2024-10-01, accessed 2026-12-29
- [Cyfrin - ABI Encode (Solidity Code Example)](https://www.cyfrin.io/glossary/abi-encode-solidity-code-example)
- [0xScourgedev - Deep Dive into abi.encode: Types, Padding, and Disassembly](https://medium.com/@scourgedev/deep-dive-into-abi-encode-types-padding-and-disassembly-84472f1b4543)
- [RareSkills - Understanding ABI encoding for function calls](https://rareskills.io/post/abi-encoding)

### Static analysers

- [crytic/slither](https://github.com/crytic/slither), [Slither - #abi-encodePacked-collision](https://github.com/crytic/slither/wiki/Detector-Documentation#abi-encodePacked-collision) and [Slither - encode_packed.py](https://github.com/crytic/slither/blob/master/slither/detectors/operations/encode_packed.py)
- [Cyfrin/aderyn](https://github.com/Cyfrin/aderyn) and [Cyfrin/aderyn - abi_encode_packed_hash_collision.rs (v0.5.8)](https://github.com/Cyfrin/aderyn/blob/aderyn-v0.5.8/aderyn_core/src/detect/high/abi_encode_packed_hash_collision.rs)

### Related articles

- [Overview of ECDSA - Elliptic Curve Digital Signature Algorithm]({{site.url_complet}}/2024/10/23/ecdsa-overview/)
- [Cyfrin First Fight 42 - Snowman Merkle Airdrop]({{site.url_complet}}/2025/07/11/cyfrin-first-fight-42-snowman-merkle-aidrop/)
- [Auditing Merkle Proofs in Solidity - How Airdrops and Bridges Accept Forged Claims]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/)
- [SSZ vs RLP: How Ethereum Serialises Data on Each Layer]({{site.url_complet}}/2026/11/04/ssz-vs-rlp-ethereum-serialization/)
- [Reading Ethereum State Without Trusting the RPC - eth_getProof Step by Step]({{site.url_complet}}/2026/12/02/eth-getproof-state-verification-step-by-step/)
- [Multicall in Solidity: CALL vs DELEGATECALL Explained]({{site.url_complet}}/2025/04/03/solidity-multicall/)
- [Cross-Chain Bridge Hacks - Ten Incidents, Five Failure Classes]({{site.url_complet}}/2026/07/31/cross-chain-bridge-hacks/)
