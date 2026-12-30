---
layout: post
title: "AWS-LC Post-Quantum Support - How ML-KEM and ML-DSA Fit in a FIPS 140-3 Module"
date:   2026-12-04
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: cryptography post-quantum
tags: cryptography post-quantum ml-kem ml-dsa fips-203 fips-204 tls rust key-encapsulation lattice
description: "AWS-LC 5.15.0 read from the code: ML-KEM and ML-DSA in the FIPS module, the certificate that approves ML-KEM, hybrid TLS groups and the aws-lc-rs API."
image: /assets/article/cryptographie/post-quantum/2026-12-04-aws-lc-ml-kem-ml-dsa-fips-library-mindmap.png
isMath: false
isMermaid: true
---

[AWS-LC](https://github.com/aws/aws-lc) is the general-purpose cryptographic library that the AWS Cryptography team maintains for AWS and its customers. It is based on Google's BoringSSL and on OpenSSL, keeps an OpenSSL-compatible API, and contains a sub-module, the "FIPS module", that NIST has validated several times under FIPS 140-3. Its Rust bindings, [aws-lc-rs](https://github.com/aws/aws-lc-rs), offer an API compatible with that of [*ring*](https://github.com/briansmith/ring), a widely used Rust cryptography crate.

This article reads AWS-LC 5.15.0 at commit `4eecb79` and aws-lc-rs 1.19.0 to find where ML-KEM and ML-DSA, the lattice algorithms of [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) and [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final), come from, which certificate approves them, which self-tests run, which TLS group fits which requirement, and what a Rust caller writes. One finding frames the rest: ML-KEM is an approved algorithm in two certificates issued in June 2026, while ML-DSA is compiled into the same module but listed in no issued certificate. The Integration Notes in the Annex collect the practical consequences.

> This article has been made with the help of [Claude Code](https://claude.com/product/claude-code) and several custom skills

[TOC]

## What you need to know first

The article assumes the reader knows key exchange, signatures and hash functions, and uses these mechanisms without deriving them.

- **Key-encapsulation mechanism (KEM).** Three algorithms: key generation; encapsulation, which uses the public key to produce a ciphertext and a shared secret; and decapsulation, which uses the private key to recover the secret from the ciphertext. ML-KEM's decapsulation uses *implicit rejection*: a bad ciphertext yields a pseudo-random secret instead of an error. The site's [ML-KEM article]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/) covers the construction.
- **ML-DSA.** The lattice signature of FIPS 204, with an optional *context string* of up to 255 bytes that binds a signature to an application. The [ML-DSA article]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/) covers it.
- **FIPS 140-3 module and certificate.** NIST's Cryptographic Module Validation Program (CMVP) validates a defined piece of code, the module, at a stated version. The certificate's *security policy* lists the approved algorithms; an algorithm absent from it is not approved, whatever the code contains.
- **Known-answer tests and pairwise consistency tests.** A known-answer test (KAT) runs an algorithm on fixed inputs and compares the output with stored values; FIPS 140-3 calls the ones run before use *CASTs*. A pairwise consistency test (PCT) checks a freshly generated key pair by using both halves, for a KEM by encapsulating and decapsulating once.
- **TLS 1.3 groups and key shares.** The client lists its key-exchange groups and sends key shares for one or two of them; the server picks one. A *hybrid* group concatenates a classical elliptic-curve share and an ML-KEM share, so the session stays secure if either holds. The [TLS 1.3 overview]({{site.url_complet}}/2024/11/04/TLS1.3-overview/) explains the handshake.
- **NIST security categories.** Categories 1, 3 and 5 mean "at least as hard to break as AES-128, AES-192, AES-256". Category 2 means as hard as finding a SHA-256 collision. ML-KEM-512/768/1024 claim categories 1/3/5; ML-DSA-44/65/87 claim 2/3/5.

## AWS-LC and its FIPS module

### Origin and layout

The repository holds two libraries: `libcrypto`, in C, provides the primitives, and `libssl` is a C++ TLS stack built on it. The version string at the analysed commit is 5.15.0. The project's post-quantum notes, `PQREADME.md`, say: "To utilize Post-Quantum key exchange in TLS we recommend using our open-source TLS implementation s2n-tls. However, AWS-LC libssl also supports Post-Quantum key exchange in TLS." The notes give no reason for the preference, so `libssl` is a documented path, not the recommended one. [s2n-tls](https://github.com/aws/s2n-tls) and the AWS Java SDK v2 on the AWS Common Runtime are the consumers the notes name.

*Implementation:* `include/openssl/base.h`, `crypto/fipsmodule/PQREADME.md`.

### The module boundary

Everything under `crypto/fipsmodule/` forms the FIPS module. The build compiles it as one translation unit: a single file includes every source file of the module, so the module is one object whose code and read-only data can be hashed. At load time a constructor hashes that region with HMAC-SHA-256 and compares the result with a value injected after the build. The post-quantum code is part of that unit: the generic KEM layer, the ML-DSA and ML-KEM wrappers and the generic signature layer are all included, and they pull in the vendored implementations.

A *FIPS build* is chosen at compile time: the CMake option `FIPS` defines `BORINGSSL_FIPS`. There is no runtime switch; `FIPS_mode_set` only reports whether the library was built that way. The rest of the article says "FIPS build" for this.

The diagram shows what sits inside the boundary (the box) and what calls into it. The EVP entry points that applications call are compiled into the module. Solid arrows are calls; the dashed arrows are the integrity check at load time and the self-tests run on first use.

```mermaid
flowchart TB
    APP["Application or aws-lc-rs"] --> EVP
    SSL["libssl (C++)<br/>key shares, sigalgs"] --> EVP
    subgraph BCM["FIPS module: bcm.c, one compilation unit"]
        EVP["EVP entry points<br/>EVP_PKEY_encapsulate, EVP_DigestSign"]
        EVP --> PKEM["evp/p_kem.c"]
        EVP --> PPQ["evp/p_pqdsa.c"]
        PKEM --> KEM["kem/kem.c<br/>generic KEM, key checks"]
        PPQ --> PQDSA["pqdsa/pqdsa.c<br/>generic PQ signature"]
        KEM --> MLKEM["ml_kem/ml_kem.c<br/>mlkem-native v2.0.0"]
        PQDSA --> MLDSA["ml_dsa/ml_dsa.c<br/>mldsa-native v2.0.0"]
        MLKEM --> SHA3["FIPS 202 (SHA-3, SHAKE)"]
        MLDSA --> SHA3
        MLKEM --> RAND["CTR-DRBG, RAND_bytes"]
        MLDSA --> RAND
        ST["self_check.c<br/>self-tests"]
        MLKEM -.->|"first use"| ST
        MLDSA -.->|"first use"| ST
    end
    CTOR["Load-time constructor<br/>HMAC-SHA-256 of module"] -.-> BCM
```

*Implementation:* `crypto/fipsmodule/bcm.c` (the includes and the load-time constructor), `crypto/fipsmodule/FIPS.md`, `CMakeLists.txt`, `include/openssl/crypto.h` (`FIPS_mode_set`).

### Validated certificates and what they approve

`FIPS.md` lists six FIPS 140-3 level 1 certificates: AWS-LC-FIPS 1.0, a NetOS dynamic-library module, 2.0 static and dynamic, and 3.1 static and dynamic. The repository stores their security policies, plus a seventh, `140sp4759.pdf` (AWS-LC FIPS 2.0.0, dynamic), that `FIPS.md` does not list. A text search of all seven PDFs shows ML-KEM in the two AWS-LC 3 policies only, and ML-DSA in none.

| Certificate | Module | Validated | ML-KEM approved | ML-DSA approved |
|---|---|---|---|---|
| [#4631](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/4631) | AWS-LC FIPS 1.0 | 6 October 2023 | no | no |
| #5146 | AWS-LC Cryptographic Module (dynamic library, NetOS) | not checked (see Gaps) | no | no |
| #4816 / #5429 | AWS-LC FIPS 2.0 static / dynamic | not checked (see Gaps) | no | no |
| [#5298](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5298) | AWS-LC 3 Cryptographic Module (dynamic), FIPS 3.1.0 | 3 June 2026 | yes, 512/768/1024 | no |
| [#5314](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5314) | AWS-LC 3 Cryptographic Module (static), FIPS 3.1.0 | 5 June 2026 | yes, 512/768/1024 | no |
| AWS-LC-FIPS 4.0 static and dynamic | in process | not issued | unknown | unknown |

In the static policy (document version 1.2, 20 May 2026), Table 5 "Approved Algorithms" lists "ML-KEM KeyGen" and "ML-KEM EncapDecap" for ML-KEM-512, -768 and -1024 under FIPS 203. The CMVP pages for #5298 and #5314, read on 4 December 2026, list the same ML-KEM entries and no ML-DSA; both certificates are "Active" until June 2031.

The certificates do not cover the code this article reads. `FIPS.md` explains that the FIPS version number "is independent of the AWS-LC version number and is incremented each time a new FIPS branch is cut from mainline". A certificate therefore applies to a FIPS branch at a stated module version, not to a library release. The analysed commit is on the main line: a FIPS build of it reports FIPS version 5 and has no certificate. The table maps the code lines this article mentions.

| Code line | Version | Branch or commit | Certificate status | Rust path |
|---|---|---|---|---|
| Main line (read here) | library 5.15.0, FIPS version 5 | `4eecb79` | none | none |
| Main line (pinned by Rust) | not read | `4378134` | none | `aws-lc-sys` 0.48.0, the default |
| FIPS 3.x branch | AWS-LC FIPS 3.1.0 | `fips-2024-09-27` | #5298 and #5314, ML-KEM approved | aws-lc-rs 1.12.0 up to (not including) 1.18.0, listed as 3.0.x |
| FIPS 4.x branch | AWS-LC-FIPS 4.x | `fips-2025-09-12-lts` at `feb4ad9` | in process | `aws-lc-fips-sys` 0.14.5, feature `fips` |

The 3.x branch name comes from the aws-lc-rs repository's top-level README, and the "3.0.x" label from the crate README; whether the crates in that range build 3.1.0 was not checked (see Gaps). For a product, the certificates give two answers:

- **ML-KEM** is available as a FIPS-approved component from the AWS-LC FIPS 3.1.0 module, built from its FIPS branch. Both AWS-LC 3 policies say: "The module does not establish SSPs using an approved key encapsulation mechanism (KEM). However, it does offer some or all of the underlying KEM cryptographic functionality to be used by an external operator/application as part of an approved KEM."
- **ML-DSA** is in no certificate, so a product that needs FIPS-approved post-quantum *signatures* cannot yet point to AWS-LC.

## ML-KEM and ML-DSA inside the module

### Two vendored implementations

AWS-LC imports its lattice code by script from the [PQ Code Package](https://github.com/pq-code-package/mlkem-native) projects, and a `META.yml` file records each import:

- **ML-KEM** comes from mlkem-native at tag v2.0.0, commit `d1b2fe7`, imported on 17 August 2026.
- **ML-DSA** comes from mldsa-native at tag v2.0.0, commit `834a90d`, imported the same day.

Each upstream library is built for one parameter set at a time. AWS-LC's wrapper therefore `#include`s the upstream source three times, once for each parameter set. Code that does not depend on the parameter set is compiled only in the first of the three passes. A configuration header adapts each import to the module:

- **SHA-3** calls are mapped to AWS-LC's own FIPS 202 implementation, so the module contains one validated Keccak.
- **Randomness** goes to `RAND_bytes`, the module's CTR-DRBG; on failure the process aborts instead of returning an error.
- **Zeroisation** of intermediate buffers uses `OPENSSL_cleanse`.
- **Native back ends** for AArch64 with Neon and for x86_64 with AVX2 are compiled in on Linux and macOS when assembly is enabled, and used when the CPU supports them. For both algorithms this contradicts the import READMEs, which say only the C code is imported, while both `importer.sh` scripts copy native back ends (see Gaps).
- **The PCT** is compiled in when, and only when, the build is a FIPS build.

*Implementation:* `crypto/fipsmodule/ml_kem/META.yml`, `ml_dsa/META.yml`, `ml_kem/mlkem_native_config.h`, `ml_dsa/mldsa_native_config.h`, `ml_kem/mlkem_native_backend.h`.

The sizes are those of the standards, as listed in `PQREADME.md`.

| Parameter set | Category | Public key (B) | Private key (B) | Ciphertext or signature (B) |
|---|---|---|---|---|
| ML-KEM-512 | 1 | 800 | 1,632 | 768 |
| ML-KEM-768 | 3 | 1,184 | 2,400 | 1,088 |
| ML-KEM-1024 | 5 | 1,568 | 3,168 | 1,568 |
| ML-DSA-44 | 2 | 1,312 | 2,560 | 2,420 |
| ML-DSA-65 | 3 | 1,952 | 4,032 | 3,309 |
| ML-DSA-87 | 5 | 2,592 | 4,896 | 4,627 |

### The input checks FIPS 203 requires

mlkem-native implements the three input checks of FIPS 203:

- **Modulus check on the encapsulation key** (FIPS 203, section 7.2). Before encapsulating, the code decodes the public key and re-encodes it; if the bytes differ, a coefficient was not reduced modulo q and the key is rejected.
- **Hash check on the decapsulation key** (section 7.3). The decapsulation key embeds a hash of the public key; decapsulation recomputes it and refuses a key where they differ.
- **Implicit rejection.** Decapsulation re-encrypts the recovered message and compares the result with the received ciphertext in constant time. The function always computes the rejection key from the secret value `z` and the ciphertext, and then copies the real key over it only if the comparison succeeded:

```c
/* crypto/fipsmodule/ml_kem/mlkem/kem.c, lines 449-457 */
  fail = mlk_ct_memcmp(ct, tmp, MLKEM_INDCCA_CIPHERTEXTBYTES);

  /* Compute rejection key */
  mlk_memcpy(tmp, sk + MLKEM_INDCCA_SECRETKEYBYTES - MLKEM_SYMBYTES,
             MLKEM_SYMBYTES);
  mlk_memcpy(tmp + MLKEM_SYMBYTES, ct, MLKEM_INDCCA_CIPHERTEXTBYTES);
  mlk_hash_j(ss, tmp, MLKEM_SYMBYTES + MLKEM_INDCCA_CIPHERTEXTBYTES);

  /* Copy true key to return buffer if fail is 0 */
  mlk_ct_cmov_zero(ss, kr, MLKEM_SYMBYTES, fail);
```

A caller therefore gets a 32-byte secret for any ciphertext of the correct length, and a tampered ciphertext only shows up later, when the two parties' keys disagree. The modulus check, on the other hand, does return an error: an invalid public key fails at `encapsulate`, not when the raw bytes are imported.

### The generic EVP interfaces

Applications reach both algorithms through the `EVP_PKEY` interface, with two key types: `EVP_PKEY_KEM` for ML-KEM and `EVP_PKEY_PQDSA` for ML-DSA. A NID such as `NID_MLKEM768` selects the parameter set, on a fresh context for key generation or in the raw-key constructors for a peer's key. Each party uses its own context. The calls below are condensed from the ML-KEM-768 example in the KEM README, with error handling removed and the comments added; they were not compiled for this article:

```c
/* Alice: key generation on a fresh context */
EVP_PKEY_CTX *ctx = EVP_PKEY_CTX_new_id(EVP_PKEY_KEM, NULL);
EVP_PKEY_CTX_kem_set_params(ctx, NID_MLKEM768);
EVP_PKEY_keygen_init(ctx);
EVP_PKEY_keygen(ctx, &alice_key);

/* Bob: a context on Alice's public key, received as raw bytes */
EVP_PKEY *alice_pub = EVP_PKEY_kem_new_raw_public_key(NID_MLKEM768, pk, pk_len);
EVP_PKEY_CTX *bob_ctx = EVP_PKEY_CTX_new(alice_pub, NULL);
EVP_PKEY_encapsulate(bob_ctx, ciphertext, &ciphertext_len,
                          shared_secret, &shared_secret_len);

/* Alice: a context on her own key pair */
EVP_PKEY_CTX *alice_ctx = EVP_PKEY_CTX_new(alice_key, NULL);
EVP_PKEY_decapsulate(alice_ctx, shared_secret, &shared_secret_len,
                          ciphertext, ciphertext_len);
```

`NULL` output buffers return the required lengths.

ML-DSA uses the existing signing calls. Two details matter for a caller:

- **Context string.** It is set with `EVP_PKEY_CTX_set1_signature_context_string` (at most 255 bytes) and only works with `EVP_DigestSign` and `EVP_DigestVerify`. `EVP_PKEY_sign` instead takes *external mu*: the message representative that FIPS 204 computes by hashing the public key, the context string and the message, supplied by the caller. Setting a context string there is an error, because mu already encodes it.
- **Private-key import.** `EVP_PKEY_pqdsa_new_raw_private_key` accepts either the expanded private key or the 32-byte seed, and regenerates the key pair from a seed.

*Implementation:* `include/openssl/evp.h`, `crypto/fipsmodule/kem/README.md`.

ML-KEM keys are validated only when the caller asks for it, or when an operation needs the check. The table shows which path runs which check.

| Path | Length | Modulus check | Hash check | PCT |
|---|---|---|---|---|
| Raw public or secret key import | yes | no | no | no |
| PKCS#8 private key in the expanded format | yes | yes | yes | yes |
| `EVP_PKEY_public_check` on a public key | n/a | yes | n/a | n/a |
| `EVP_PKEY_check`, `EVP_PKEY_kem_check_key` or `EVP_PKEY_public_check` on a key pair | n/a | yes | yes | yes |
| `EVP_PKEY_encapsulate` | n/a | yes | n/a | n/a |
| `EVP_PKEY_decapsulate` | n/a | n/a | yes | n/a |

The PKCS#8 path runs its PCT with deterministic encapsulation randomness, derived from the public-key hash already stored in the private key. Parsing an expanded-format key therefore draws nothing from the random generator, except for the first lazy self-test in a FIPS build. PKCS#8 keys in the seed format, or with both a seed and an expanded key, run key generation instead, and in a FIPS build its PCT draws from the random generator on every parse.

ML-DSA keys get less. A raw public key is checked for length only. A raw expanded private key is checked for length, and the public key is recomputed from it. A seed regenerates the key pair, and a PKCS#8 key that carries both a seed and an expanded key is rejected if the two disagree. `EVP_PKEY_check` and `EVP_PKEY_public_check` return "operation not supported" for ML-DSA keys.

*Implementation:* `crypto/fipsmodule/kem/kem.c` (`KEM_check_key`, `kem_check_pct`, `KEM_KEY_set_raw_expanded_secret_key`), `crypto/evp_extra/evp_asn1.c` (`EVP_PKEY_check`, `EVP_PKEY_public_check`), `crypto/fipsmodule/pqdsa/pqdsa.c`.

## Self-tests: what runs at load time and what runs later

The ML-KEM and ML-DSA KATs do not run when the library loads. The code splits its KATs into two groups. The *fast* group runs in the load-time constructor, after the jitter-entropy start-up, the SHA-256 and HMAC KATs and the integrity HMAC. The *lazy* group, which includes the post-quantum KATs, is deferred "until the corresponding algorithm is actually exercised, in FIPS mode" and guarded by a once-flag so each test runs once per process.

The security policy of the AWS-LC 3 module describes the same arrangement for ML-KEM: the CASTs run on "first usage of key pair generation, encapsulation or decapsulation services". The sequence below shows the order for a process that generates an ML-KEM key; the dashed arrow is the abort path.

```mermaid
sequenceDiagram
    autonumber
    participant L as Loader
    participant C as Constructor in bcm.c
    participant A as Application
    participant K as ML-KEM code
    participant T as self_check.c
    L->>C: library loaded
    C->>C: jitter entropy init, SHA-256 and HMAC KATs
    C->>C: HMAC-SHA-256 over module, compare
    C->>T: fast KATs (AES, SHA-2, HKDF, CTR-DRBG and others)
    A->>K: first ML-KEM keygen, encaps or decaps
    K->>T: boringssl_ensure_ml_kem_self_test (once)
    T->>T: ML-KEM-512 KATs: keygen, encaps, decaps, implicit rejection
    K->>K: keygen, then PCT: encaps and decaps, compare secrets
    K-->>A: on any failure: AWS_LC_FIPS_failure aborts the process
    A->>K: later calls: no KAT, PCT on each keygen
```

Four details are visible in the code:

- **One parameter set is tested.** The ML-KEM CAST uses ML-KEM-512 vectors; the ML-DSA CAST uses ML-DSA-44 vectors for key generation, signing with a fixed `rnd`, the 32-byte signing randomness of FIPS 204, and verification.
- **The PCT runs on every key generation in a FIPS build.** For ML-KEM it encapsulates to the new public key, decapsulates with the new private key and compares the secrets in constant time; a mismatch ends in `AWS_LC_FIPS_failure("ML-KEM keygen PCT failed")`. ML-DSA signs and verifies instead.
- **Failure is fatal by default.** In a FIPS build, `AWS_LC_FIPS_failure` prints the message and aborts the process. The security policy describes the same error state: the module is aborted and must be restarted. In a non-FIPS build the function only prints.
- **The failure callback changes that.** A static-library FIPS build with `AWSLC_FIPS_FAILURE_CALLBACK`, in an application that defines `AWS_LC_fips_failure_callback`, calls that function with the message and then returns. A key generation whose PCT failed then returns an error to its caller. Whether such a build still matches the validated configuration is not stated in the sources (see Gaps).
- **The tests can be broken on purpose, for testing only.** The compile-time flag `BORINGSSL_FIPS_BREAK_TESTS`, ending in S, enables the runtime environment variable `BORINGSSL_FIPS_BREAK_TEST`, without the S. Its values `MLKEM_PWCT` and `MLDSA_PWCT` make the PCT fail so the error path can be shown. Normal builds do not define the flag.

For a long-running service, the lazy design moves both the KAT's cost and its possible abort into the first request that uses ML-KEM or ML-DSA. `BORINGSSL_self_test()` runs every test on demand, the lazy ones included, with three caveats:

- **It can still abort.** Its comment says it "does not abort if any tests fail", but every known-answer comparison goes through `AWS_LC_FIPS_failure`, and the ML-DSA test also calls it directly. A KAT mismatch therefore aborts a FIPS build without the callback; only a failure reported as a return code gives 0.
- **It only moves the abort.** Called at start-up, it takes a possible failure out of the first request rather than avoiding it.
- **It does not set the once-flags,** so the first post-quantum call still runs its KAT.

*Implementation:* `crypto/fipsmodule/self_check/self_check.c` (the lazy-test section, `boringssl_self_test_ml_kem`, `boringssl_self_test_ml_dsa`, the once-guards, `BORINGSSL_self_test`), `ml_kem/mlkem/kem.c` (`mlk_check_pct`), `ml_kem/ml_kem.c` (`ml_kem_common_keypair`), `bcm.c` (`AWS_LC_FIPS_failure`), `crypto/internal.h` (callback semantics).

## Post-quantum key exchange in libssl

### The six groups

`libssl` defines three hybrid groups from [RFC 10024](https://datatracker.ietf.org/doc/html/rfc10024) and three pure ML-KEM groups from [draft-connolly-tls-mlkem-key-agreement](https://datatracker.ietf.org/doc/draft-connolly-tls-mlkem-key-agreement/). A hybrid share, and the hybrid secret, are the concatenation of the two components in the order the group defines. The sizes in the table match RFC 10024, checked by recomputing them from the component sizes. The header still cites the hybrids under `draft-kwiatkowski-tls-ecdhe-mlkem`, the draft that became RFC 10024.

| Group (name in AWS-LC) | Code point | First, then second component | Client share (B) | Server share (B) | Secret (B) | IANA "Recommended" |
|---|---|---|---|---|---|---|
| X25519MLKEM768 | `0x11EC` | ML-KEM-768, X25519 | 1,216 | 1,120 | 64 | Y |
| SecP256r1MLKEM768 | `0x11EB` | P-256, ML-KEM-768 | 1,249 | 1,153 | 64 | N |
| SecP384r1MLKEM1024 | `0x11ED` | P-384, ML-KEM-1024 | 1,665 | 1,665 | 80 | N |
| MLKEM512 | `0x0200` | ML-KEM-512 only | 800 | 768 | 32 | n/a (draft) |
| MLKEM768 | `0x0201` | ML-KEM-768 only | 1,184 | 1,088 | 32 | n/a (draft) |
| MLKEM1024 | `0x0202` | ML-KEM-1024 only | 1,568 | 1,568 | 32 | n/a (draft) |

*Implementation:* `include/openssl/ssl.h` (group identifiers), `ssl/ssl_key_share.cc` (`kNamedGroups`, `kHybridGroups`).

The order inside X25519MLKEM768 differs from the other two because of FIPS; the comment in AWS-LC's `kHybridGroups` reads "MLKEM768 is sent first due to FIPS requirements." RFC 10024, in its section 5 on regulatory context, summarises [NIST SP 800-56C Rev. 2](https://csrc.nist.gov/pubs/sp/800/56/c/r2/final) as approving HKDF over two concatenated secrets "with the condition that the first one is computed by a FIPS-approved key-establishment scheme".

The RFC therefore puts ML-KEM first in X25519MLKEM768, because X25519 is not an approved scheme, and ECDH first in the NIST-curve groups, because certified secp256r1 implementations "will remain more ubiquitous". NIST IR 8547, in its section 3.2.1 on hybrid key-establishment techniques, announces that SP 800-56C "will also be updated to reflect that the ordering of Z and T can be reversed". The order matters under the current text and may stop mattering after that revision.

Whether a session on the default group counts as FIPS-approved key establishment is answered only in part:

- **RFC 10024, section 5**, presents its notes as informal. It says all three groups "permit FIPS-approved key derivation", and that for X25519MLKEM768 the ML-KEM implementation must be certified, which #5298 and #5314 provide.
- **[NIST IR 8547](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf), section 3.2.1**, says that "any shared secret key generated as specified in FIPS 203 may be used as the value Z" in the composite mode of SP 800-56C.
- **The AWS-LC 3 security policy** does not mention the hybrid TLS groups. It says the module "does not establish SSPs using an approved key encapsulation mechanism" but offers the KEM functionality "to be used by an external operator/application as part of an approved KEM"; `libssl`, outside the module, is such an application. `FIPS.md` states that the AWS-LC team cannot answer questions about using AWS-LC in a FIPS-compliant manner.

So X25519MLKEM768 fits the SP 800-56C rule, as RFC 10024 states it, when its ML-KEM half comes from the certified module, but no source here confirms that a validation counts such a session as approved (see Gaps). SecP256r1MLKEM768 is for a policy that requires both halves to be approved.

### What a client offers by default

With no configuration, an AWS-LC client lists six groups in this order: X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024, X25519, P-256, P-384. It then sends two key shares: one for the first group, and one for the first group of the other kind (post-quantum or classical), so that a server without ML-KEM does not cost a HelloRetryRequest round trip. The pure ML-KEM groups are never in the default list; they must be configured.

```mermaid
sequenceDiagram
    participant C as Client (AWS-LC defaults)
    participant S as Server
    C->>S: ClientHello, supported_groups: X25519MLKEM768, SecP256r1MLKEM768, SecP384r1MLKEM1024, X25519, P-256, P-384
    Note over C,S: key_share: X25519MLKEM768 (1,216 B) and X25519 (32 B)
    alt server supports X25519MLKEM768
        S->>C: ServerHello, key_share X25519MLKEM768 (1,120 B)
        Note over C,S: secret = ML-KEM-768 secret, then X25519 secret (64 B)
    else server is classical only
        S->>C: ServerHello, key_share X25519 (32 B)
    end
```

So the default ClientHello carries 1,248 bytes of key-exchange data, 1,256 with the two 4-byte entry headers (group and length), against 32 for an X25519-only client. A server that selects a group the client did not send a share for triggers a HelloRetryRequest. Under the default list that applies to every group other than X25519MLKEM768 and X25519, in particular to SecP384r1MLKEM1024 on a CNSA 2.0 server.

*Implementation:* `ssl/extensions.cc` (`kDefaultGroups`, `ssl_setup_key_shares`).

### Which group for which requirement

The group list is set with `SSL_CTX_set1_groups_list` and the names of the table; the string below comes from AWS-LC's tests:

```c
/* group string taken from ssl/ssl_ciphers_test.cc, line 471 */
SSL_CTX_set1_groups_list(ctx, "SecP384r1MLKEM1024:X25519MLKEM768:SecP256r1MLKEM768");
```

Four sources drive the choice:

- RFC 10024 states what each hybrid is for.
- [NIST IR 8547](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) (October 2026) recommends ML-KEM-768 "as the default parameter set".
- The NSA's [December 2026 advisory](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF) restates CNSA 2.0 as ML-KEM-1024 and ML-DSA-87 for national security systems, and asks for RFC 10024 where a hybrid is needed.
- The UK NCSC's [TLS guidance update](https://www.ncsc.gov.uk/blogs/post-quantum-updates-to-our-tls-guidance) (15 October 2026) recommends both hybrid and pure options.

The flowchart turns them into a decision; each arrow is a yes or no answer.

```mermaid
flowchart TD
    Q1{"System under CNSA 2.0?"} -->|"yes"| G384["SecP384r1MLKEM1024 (0x11ED)<br/>or MLKEM1024 if the profile requires pure PQ"]
    Q1 -->|"no"| Q2{"Policy requires both halves<br/>FIPS-approved, not only the first?"}
    Q2 -->|"yes"| G256["SecP256r1MLKEM768 (0x11EB)<br/>ECDH first, P-256 certified"]
    Q2 -->|"no"| Q3{"Policy requires PQ-only key exchange?"}
    Q3 -->|"yes"| GPURE["MLKEM768 or MLKEM1024<br/>(0x0201 / 0x0202), opt-in"]
    Q3 -->|"no"| GX["X25519MLKEM768 (0x11EC)<br/>default; ML-KEM half from the certified module"]
```

The flowchart's branches rest on these reasons:

- **General use.** X25519MLKEM768 is the AWS-LC default, the only group IANA marks Recommended, and the most widely deployed hybrid, as the [post-quantum overview]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/) describes. Its approved component, ML-KEM-768, is covered by #5298 and #5314.
- **FIPS with both halves approved.** RFC 10024 describes SecP256r1MLKEM768 as the group for "use cases that require both shared secrets to be generated by FIPS-approved mechanisms".
- **CNSA 2.0.** SecP384r1MLKEM1024 is the only hybrid with ML-KEM-1024, and RFC 10024 places it in "high-security environments". The [CNSA 2.0 TLS profile draft](https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/) cited by the NSA may require pure ML-KEM-1024 instead (see Gaps). Whether a given system falls under CNSA 2.0, and by when, is the subject of the [national deadlines article]({{site.url_complet}}/2026/12/04/post-quantum-migration-deadlines-by-country/).
- **Pure ML-KEM.** For a policy that requires post-quantum-only key exchange. The shares are smaller than the hybrids', but security rests on ML-KEM alone, and the code points come from a draft that was not yet an RFC when the NCSC update was published.

Each leaf names only the first entry of the list, and `SSL_CTX_set1_groups_list` takes an ordered list. Adding X25519 or P-256 after it lets a server without ML-KEM still connect, in a classical-only session; leaving them out makes that handshake fail. The test string quoted above checks the parser and is not a recommendation; it has no classical fallback.

### ML-DSA signature schemes in TLS 1.3

`libssl` defines three ML-DSA signature schemes, code points `0x0904` to `0x0906`, from [draft-ietf-tls-mldsa](https://datatracker.ietf.org/doc/draft-ietf-tls-mldsa/). They appear in both default lists, the one an endpoint advertises for verifying and the one it may sign with, after the ECDSA and RSA schemes and before the SHA-1 schemes. They are refused below TLS 1.3. An AWS-LC client therefore accepts an ML-DSA certificate, and an AWS-LC server that holds an ML-DSA key can sign its handshake with it.

*Implementation:* `include/openssl/ssl.h` (`SSL_SIGN_MLDSA44` to `SSL_SIGN_MLDSA87`), `ssl/extensions.cc` (`kVerifySignatureAlgorithms`, `kSignSignatureAlgorithms`).

## Assurance beyond the FIPS certificate

Beyond the lab testing behind a certificate, the post-quantum code carries several kinds of evidence. Proofs cover every input within their stated scope; tests cover the inputs they were run on.

| Evidence | Kind | What it establishes | ML-KEM | ML-DSA | Where it lives |
|---|---|---|---|---|---|
| CBMC | proof | no undefined behaviour (out-of-bounds access, overflow) in the C code, under the stated contracts | yes | yes | contracts in AWS-LC, proofs upstream |
| HOL Light | proof | functional correctness of native assembly routines | AArch64 and x86_64 back ends | AArch64 and x86_64 back ends | upstream only |
| s2n-bignum, SAW, NSym | proof | verified big-number and curve assembly, and proofs run in AWS-LC's CI | not shown | not shown | [s2n-bignum](https://github.com/awslabs/s2n-bignum), [aws-lc-verification](https://github.com/awslabs/aws-lc-verification) |
| Constant-time validation | test | no secret reaches a branch, a memory index or a division, under valgrind | yes | yes | AWS-LC build option |
| ACVP | test | output matches NIST's expected results for key generation, encapsulation, decapsulation, both ML-KEM key checks, signing and verification | yes | yes | AWS-LC, plus [ACVP-Server](https://github.com/usnistgov/ACVP-Server) vectors for ML-DSA |
| [Wycheproof](https://github.com/C2SP/wycheproof) | test | edge cases: 18 vector files for all parameter sets | yes | yes | AWS-LC test suite |
| [LibMLKEM](https://github.com/awslabs/LibMLKEM) KATs | test | agreement with a separate implementation in the SPARK subset of Ada | yes | no | AWS-LC |

The CBMC contracts sit in the source and are removed by the preprocessor in normal builds. In the PCT declaration below, the two `requires(memory_no_alias(...))` clauses are the memory-safety preconditions the proof relies on, and the `ensures` clause bounds the return values:

```c
/* crypto/fipsmodule/ml_kem/mlkem/kem.c, lines 124-133 */
static int mlk_check_pct(uint8_t const pk[MLKEM_INDCCA_PUBLICKEYBYTES],
                         uint8_t const sk[MLKEM_INDCCA_SECRETKEYBYTES],
                         MLK_CONFIG_CONTEXT_PARAMETER_TYPE context)
__contract__(
  requires(memory_no_alias(pk, MLKEM_INDCCA_PUBLICKEYBYTES))
  requires(memory_no_alias(sk, MLKEM_INDCCA_SECRETKEYBYTES))
  ensures(return_value == 0 || return_value == MLK_ERR_OUT_OF_MEMORY ||
          return_value == MLK_ERR_RNG_FAIL ||
          return_value == MLK_ERR_PCT_FAIL)
);
```

No third-party audit report of the post-quantum code is shipped or linked in either repository.

*Implementation:* `crypto/fipsmodule/ml_kem/README.md` and `ml_dsa/README.md`, the native back-end headers under `ml_kem/mlkem/native/` and `ml_dsa/mldsa/native/`, `.github/workflows/formal-verification.yml`, `util/fipstools/acvp/ACVP.md`, `third_party/vectors/converted/wycheproof/testvectors_v1/`.

## The Rust API in aws-lc-rs

### Crates and the AWS-LC they build

aws-lc-rs sits on one of two `-sys` crates, each of which compiles a pinned copy of AWS-LC from a git submodule.

```mermaid
flowchart LR
    APP["Rust application"] --> RS["aws-lc-rs 1.19.0<br/>kem, signature"]
    RS -->|"default or feature non-fips"| SYS["aws-lc-sys 0.48.0<br/>AWS-LC main at 4378134"]
    RS -->|"feature fips"| FSYS["aws-lc-fips-sys 0.14.5<br/>branch fips-2025-09-12-lts at feb4ad9"]
    FSYS --> F4["AWS-LC-FIPS 4.x<br/>submitted, not yet certified"]
```

Four consequences follow from those pins:

- **The `fips` feature in 1.19.0 builds the 4.x module, which has no certificate yet.** The crate README says `aws-lc-fips-sys` binds "AWS-LC-FIPS 4.x" from the `fips-2025-09-12-lts` branch, and the submodule pin agrees. `FIPS.md` lists 4.0 as tested by an accredited lab and submitted to NIST.
- **A certified build needs an older aws-lc-rs.** The crate README's table maps the 2.0.x module to aws-lc-rs below 1.12.0 and the 3.0.x module to versions below 1.18.0, so 3.0.x means 1.12.0 up to (not including) 1.18.0. It tells teams that must stay on an older module to pin a version. The certificates name 3.1.0; whether the crates in that range build 3.1.0 was not checked (see Gaps).
- **One README is out of date.** The aws-lc-rs repository's top-level README still says `aws-lc-fips-sys` binds 3.x, from `fips-2024-09-27`.
- **The crates build other commits.** This article reads AWS-LC at `4eecb79`; `aws-lc-sys` 0.48.0 builds `4378134`. Statements about the C code carry over only where that code is the same.

*Implementation:* `aws-lc-rs/.gitmodules`, `aws-lc-rs/README.md` (section "fips"), the top-level `README.md`, `aws-lc-rs/Cargo.toml` (`[features]`).

### ML-KEM from Rust

The `kem` module exposes one constant per parameter set, a private `DecapsulationKey`, a public `EncapsulationKey`, and types for the ciphertext and the shared secret. The example below is the crate's documentation example from `src/kem.rs`, with the `//!` prefixes removed; it was not compiled or run for this article:

```rust
use aws_lc_rs::{
    kem::{Ciphertext, DecapsulationKey, EncapsulationKey},
    kem::{ML_KEM_512}
};

// Alice generates their (private) decapsulation key.
let decapsulation_key = DecapsulationKey::generate(&ML_KEM_512)?;

// Alices computes the (public) encapsulation key.
let encapsulation_key = decapsulation_key.encapsulation_key()?;

let encapsulation_key_bytes = encapsulation_key.key_bytes()?;

// Alice sends the encapsulation key bytes to bob through some
// protocol message.
let encapsulation_key_bytes = encapsulation_key_bytes.as_ref();

// Bob constructs the (public) encapsulation key from the key bytes provided by Alice.
let retrieved_encapsulation_key = EncapsulationKey::new(&ML_KEM_512, encapsulation_key_bytes)?;

// Bob executes the encapsulation algorithm to to produce their copy of the secret, and associated ciphertext.
let (ciphertext, bob_secret) = retrieved_encapsulation_key.encapsulate()?;

// Alice receives ciphertext bytes from bob
let ciphertext_bytes = ciphertext.as_ref();

// Bob sends Alice the ciphertext computed from the encapsulation algorithm, Alice runs decapsulation to derive their
// copy of the secret.
let alice_secret = decapsulation_key.decapsulate(Ciphertext::from(ciphertext_bytes))?;

// Alice and Bob have now arrived to the same secret
assert_eq!(alice_secret.as_ref(), bob_secret.as_ref());

# Ok::<(), aws_lc_rs::error::Unspecified>(())
```

The example is quoted unchanged, including its typos ("Alices computes", "to to produce") and a comment about Alice receiving the ciphertext that sits one step before Bob sends it. The last line is a doctest marker. Moving to ML-KEM-768, the parameter set NIST IR 8547 recommends, only changes the constant. The module's doc comment still mentions "Kyber Round 3" and a `KYBER512_R3` constant that the code no longer defines.

Persistence has one surprise. `DecapsulationKey::key_bytes` returns the expanded FIPS 203 private key, and `DecapsulationKey::new` restores it after a length check only. A key restored that way cannot return its public key, and the crate's own test asserts the error:

```rust
// aws-lc-rs/src/kem.rs, test_kem_e2e (lines 667-672)
            let priv_key_bytes = priv_key.key_bytes().unwrap();
            let priv_key_from_bytes =
                DecapsulationKey::new(algorithm, priv_key_bytes.as_ref()).unwrap();

            // Keys reconstructed from bytes cannot provide encapsulation_key()
            assert!(priv_key_from_bytes.encapsulation_key().is_err());
```

An application that stores a decapsulation key must store the encapsulation key bytes as well. Corrupted private-key bytes pass `new`. Corruption of the embedded public key or its hash fails at `decapsulate`, through the hash check; corruption elsewhere goes unnoticed and only shows up as a key mismatch, because of implicit rejection.

### ML-DSA from Rust

ML-DSA lives in the `signature` module, with one verification constant and one signing constant per parameter set, and `PqdsaKeyPair` for keys. This is the crate's documentation example from `src/signature.rs`, with the `//!` prefixes removed and otherwise unchanged; it was not compiled or run for this article:

```rust
use aws_lc_rs::encoding::AsDer;
use aws_lc_rs::signature::{KeyPair, PqdsaKeyPair, UnparsedPublicKey, ML_DSA_44, ML_DSA_44_SIGNING};

fn main() -> Result<(), aws_lc_rs::error::Unspecified> {
    let signing_alg = &ML_DSA_44_SIGNING;
    let key_pair = PqdsaKeyPair::generate(signing_alg)?;

    // Sign the message "hello, world".
    const MESSAGE: &[u8] = b"hello, world";
    let mut signature = vec![0; signing_alg.signature_len()];
    let signature_len = key_pair.sign(MESSAGE, &mut signature)?;
    assert_eq!(signature_len, signature.len());

    // Verify the signature.
    let public_key_bytes = key_pair.public_key().as_der()?;
    let public_key = UnparsedPublicKey::new(&ML_DSA_44, public_key_bytes.as_ref());
    public_key.verify(MESSAGE, &signature)?;

    Ok(())
}
```

`PqdsaKeyPair` can also be built from a 32-byte seed, raw private-key bytes or PKCS#8. `sign` takes no context string, so every signature uses the empty context; a protocol that defines one has to use the C API. A comment on `sign` reads "Approved for all supported algorithms: ML-DSA-44, ML-DSA-65, ML-DSA-87". It refers to the *service indicator*, AWS-LC's per-thread signal that an approved service ran with approved parameters, which the security policy describes as identifying "when an approved service is called". An application that reads the indicator after an ML-DSA signature therefore sees "approved", although no issued certificate lists ML-DSA.

*Implementation:* `aws-lc-rs/src/kem.rs`, `aws-lc-rs/src/signature.rs`, `aws-lc-rs/src/pqdsa/key_pair.rs` (`sign`).

## Conclusion

The AWS-LC code at 5.15.0 contains complete ML-KEM and ML-DSA implementations inside its FIPS module boundary. The certified module is a different build: AWS-LC FIPS 3.1.0, from a FIPS branch, and it approves only ML-KEM.

- **Code.** Both algorithms are imported from mlkem-native and mldsa-native v2.0.0 and wired to the module's SHA-3, DRBG and zeroisation.
- **Certificates.** #5298 and #5314 for AWS-LC FIPS 3.1.0, issued in June 2026, approve ML-KEM-512/768/1024. None approves ML-DSA; the 4.0 module is in process. The analysed main-line code has no certificate.
- **Self-tests.** The ML-KEM and ML-DSA KATs run once, on first use; a PCT runs on every key generation in a FIPS build; any failure aborts the process by default, unless a static build uses the failure callback.
- **TLS.** X25519MLKEM768 is offered first by default, with an X25519 fallback share; its ML-KEM-first order fits the SP 800-56C rule as RFC 10024 states it, but no source confirms how a validation treats the session. The other two hybrids, the pure ML-KEM groups and the ML-DSA signature schemes are available for TLS 1.3.
- **Rust.** aws-lc-rs 1.19.0 exposes both algorithms, with no ML-DSA context string, and its `fips` feature builds the uncertified 4.x module.

One caveat applies to every FIPS claim above. A statement that "AWS-LC is FIPS-validated" covers ML-KEM only for the 3.1.0 module, built and run as its security policy describes: the static or dynamic `bcm.o`, on the tested operational environments, which are Amazon Linux 2023 on Graviton4 and on Intel Xeon Platinum 8375C, in the approved mode the module enters after its self-tests.

The diagram summarises which code line carries which approval: the code lines and the Rust crate on the left, what each one has been approved for in the middle, and what a TLS or Rust caller gets on the right.

```mermaid
flowchart LR
    MAIN["AWS-LC 5.15.0 main line<br/>ML-KEM and ML-DSA in the module"] --> NONE["No certificate"]
    MAIN --> SRC["mlkem-native and mldsa-native v2.0.0"]
    F3["AWS-LC FIPS 3.1.0<br/>#5298 and #5314, June 2026"] --> KEMOK["ML-KEM-512/768/1024 approved"]
    F3 --> DSANO["ML-DSA in no certificate"]
    F4["AWS-LC-FIPS 4.0"] --> INPROC["In process, contents not public"]
    KEMOK --> TLS["TLS default X25519MLKEM768<br/>ML-KEM half from the certified module"]
    TLS --> OPEN["Approved session?<br/>no source confirms"]
    RUST["aws-lc-rs 1.19.0, feature fips"] --> F4
    RUST --> CTX["ML-DSA with an empty context string"]
    MAIN -->|"in a FIPS build"| ST["Self-tests: KATs on first use<br/>PCT on every key generation<br/>failure aborts by default"]
```

![Mindmap of AWS-LC post-quantum support covering the library, the FIPS 140-3 module and its certificates, the ML-KEM and ML-DSA code, self-tests, TLS 1.3 groups, assurance and the aws-lc-rs Rust API]({{site.url_complet}}/assets/article/cryptographie/post-quantum/2026-12-04-aws-lc-ml-kem-ml-dsa-fips-library-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses, from the general cryptographic and FIPS vocabulary to the AWS-LC and PQ Code Package names.

| Term | Definition |
|------|------------|
| **Key-encapsulation mechanism (KEM)** | A public-key scheme made of key generation, encapsulation and decapsulation, which together give two parties a shared secret. |
| **Implicit rejection** | ML-KEM's answer to an invalid ciphertext: a pseudo-random secret derived from `z` and the ciphertext, instead of an error. |
| **Security category** | NIST's strength levels 1 to 5, measured against breaking AES-128, SHA-256, AES-192, SHA-384 and AES-256. |
| **FIPS 140-3** | The US and Canadian standard for cryptographic modules; CMVP issues certificates under it for one module version. |
| **Security policy** | The public document attached to a certificate; its approved-algorithm table defines what the certificate covers. |
| **CAST** | Cryptographic algorithm self-test: a known-answer test run before an algorithm is used. |
| **Lazy self-test** | A CAST that AWS-LC defers to the first use of the algorithm, run once per process. |
| **Pairwise consistency test (PCT)** | A check on a new key pair that uses both halves and compares the results. |
| **Service indicator** | AWS-LC's per-thread counter that increments when an approved service runs with approved parameters. |
| **Hybrid group** | A TLS 1.3 group that concatenates an ECDH share and an ML-KEM share and combines both secrets. |
| **mlkem-native / mldsa-native** | PQ Code Package implementations of ML-KEM and ML-DSA with CBMC contracts and native back ends. |
| **CBMC** | The C Bounded Model Checker, used to prove the absence of undefined behaviour under stated contracts. |
| **HOL Light** | An interactive theorem prover, used upstream to prove assembly routines correct. |
| **ACVP** | NIST's Automated Cryptographic Validation Protocol for testing algorithm implementations. |
| **Context string** | An optional ML-DSA input of up to 255 bytes, signed with the message to separate applications. |

### Integration Notes

Each row pairs a behaviour of AWS-LC or aws-lc-rs that a caller may not expect with what to do about it.

| Behaviour | What an integrator should do |
|-----------|------------------------------|
| The aws-lc-rs `fips` feature in 1.19.0 builds the submitted 4.x branch. | For a certified module, pin aws-lc-rs from 1.12.0 up to (not including) 1.18.0 (listed as 3.0.x) and confirm that its `aws-lc-fips-sys` builds 3.1.0, the version the certificates name. |
| ML-KEM and ML-DSA KATs run on first use. | Expect the first post-quantum call to carry the KAT's cost and possible abort. `BORINGSSL_self_test()` at start-up moves a KAT abort to start-up, but does not set the once-flags. |
| A self-test failure aborts the process in a FIPS build. | The failure callback (static FIPS builds only) lets the application log instead; check with the compliance team whether such a build is acceptable. |
| Raw ML-KEM key import checks the length only. | Handle errors from `encapsulate`, or call `EVP_PKEY_public_check` on keys received from peers. ML-DSA keys have no such check. |
| A tampered ciphertext decapsulates to a random secret. | Authenticate the derived key, for example with an AEAD tag or the TLS Finished message, before relying on it. |
| An aws-lc-rs `DecapsulationKey` restored from bytes cannot return its encapsulation key. | Store the encapsulation key bytes next to the decapsulation key. |
| aws-lc-rs signs ML-DSA with an empty context string. | Use `EVP_PKEY_CTX_set1_signature_context_string` from C when the protocol defines a context. |
| The default group list starts with X25519MLKEM768. | Under CNSA 2.0, set the group list explicitly; otherwise SecP384r1MLKEM1024 costs a HelloRetryRequest. |

### Timeline

Events up to 4 December 2026.

| Date | Event | Source |
|------|-------|--------|
| 6 October 2023 | CMVP issues #4631 for AWS-LC FIPS 1.0, without post-quantum algorithms. | [CMVP #4631](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/4631) |
| 13 August 2024 | NIST publishes FIPS 203 (ML-KEM) and FIPS 204 (ML-DSA). | [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| 3 and 5 June 2026 | CMVP issues #5298 and #5314 for the AWS-LC 3 module, the first AWS-LC certificates that approve ML-KEM. | [CMVP #5298](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5298), [CMVP #5314](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5314) |
| August 2026 | IETF publishes RFC 10024, fixing the three hybrid code points and their component order. | [RFC 10024](https://www.rfc-editor.org/rfc/rfc10024.html) |
| 17 August 2026 | mlkem-native v2.0.0 and mldsa-native v2.0.0 imported into AWS-LC. | [`ml_kem/META.yml`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/ml_kem/META.yml), [`ml_dsa/META.yml`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/ml_dsa/META.yml) |
| October 2026 | NIST IR 8547 recommends ML-KEM-768 as the default parameter set. | [NIST IR 8547](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf) |
| December 2026 | NSA advisory restates CNSA 2.0 as ML-KEM-1024 and ML-DSA-87 and refers hybrids to RFC 10024. | [NSA advisory](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF) |
| 2 December 2026 | aws-lc-rs commit `b460600` (1.19.0), with `aws-lc-fips-sys` on the FIPS 4.x branch. | [aws-lc-rs at `b460600`](https://github.com/aws/aws-lc-rs/tree/b4606001f381ac3a344f0ba189e443b9dcd0a733) |
| 4 December 2026 | AWS-LC commit `4eecb79` (version string 5.15.0); `FIPS.md` lists the 4.0 module as in process. | [AWS-LC at `4eecb79`](https://github.com/aws/aws-lc/tree/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1) |

### Source map

Line numbers for the code cited in the body, at AWS-LC `4eecb79` and aws-lc-rs `b460600`.

| Topic | File | Symbol or passage | Lines |
|---|---|---|---|
| Module boundary and integrity test | [`crypto/fipsmodule/bcm.c`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/bcm.c) | includes; `BORINGSSL_bcm_power_on_self_test`; `AWS_LC_FIPS_failure` | 117-137; 266; 392 |
| Lazy and on-demand self-tests | [`crypto/fipsmodule/self_check/self_check.c`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/self_check/self_check.c) | lazy section; ML-KEM KAT; ML-DSA KAT; once-guards; `BORINGSSL_self_test`; start-up | 423; 804; 1508; 2494, 2506; 3104; 3121 |
| ML-KEM PCT and FIPS 203 checks | [`crypto/fipsmodule/ml_kem/mlkem/kem.c`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/ml_kem/mlkem/kem.c) | `mlk_check_pct`; modulus check; hash check; implicit rejection | 148 (called at 257); 331; 422; 449-457 |
| PCT failure handling | [`crypto/fipsmodule/ml_kem/ml_kem.c`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/ml_kem/ml_kem.c) | `ml_kem_common_keypair` | 365 |
| KEM key validation | [`crypto/fipsmodule/kem/kem.c`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/kem/kem.c) | `kem_check_pct`; `KEM_check_key`; `KEM_KEY_set_raw_expanded_secret_key` | 417; 479; 602 |
| EVP key checks | [`crypto/evp_extra/evp_asn1.c`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/evp_extra/evp_asn1.c) | `EVP_PKEY_check`; `EVP_PKEY_public_check` | 259; 306 |
| ML-DSA key import | [`crypto/fipsmodule/pqdsa/pqdsa.c`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/pqdsa/pqdsa.c) | raw public, seed, private and combined imports | 76-215 |
| TLS identifiers | [`include/openssl/ssl.h`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/include/openssl/ssl.h) | ML-DSA signature schemes; key-exchange groups | 1237-1239; 2860-2870 |
| Hybrid group order | [`ssl/ssl_key_share.cc`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/ssl/ssl_key_share.cc) | `kNamedGroups`; `kHybridGroups` | 673; 696 |
| TLS defaults | [`ssl/extensions.cc`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/ssl/extensions.cc) | `kDefaultGroups`; `kVerifySignatureAlgorithms`; `kSignSignatureAlgorithms`; `ssl_setup_key_shares` | 205; 287; 316; 2174 |
| Rust ML-KEM | [`aws-lc-rs/src/kem.rs`](https://github.com/aws/aws-lc-rs/blob/b4606001f381ac3a344f0ba189e443b9dcd0a733/aws-lc-rs/src/kem.rs) | `ML_KEM_512` to `ML_KEM_1024`; doc example; `test_kem_e2e` | 76-100; 6-46; 667-672 |
| Rust ML-DSA | [`aws-lc-rs/src/signature.rs`](https://github.com/aws/aws-lc-rs/blob/b4606001f381ac3a344f0ba189e443b9dcd0a733/aws-lc-rs/src/signature.rs) | `ML_DSA_*` constants; ML-DSA doc example | 1214-1235; 217-240 |
| Rust ML-DSA signing | [`aws-lc-rs/src/pqdsa/key_pair.rs`](https://github.com/aws/aws-lc-rs/blob/b4606001f381ac3a344f0ba189e443b9dcd0a733/aws-lc-rs/src/pqdsa/key_pair.rs) | `PqdsaKeyPair::sign` | 240 |

## Frequently Asked Questions

**Q: Is ML-DSA in AWS-LC FIPS-validated?**

Not at 4 December 2026. The ML-DSA code is inside the module boundary, has a lazy KAT and a PCT, and the code's service indicator marks it as approved. But no issued AWS-LC certificate lists ML-DSA in its approved algorithms. The 4.0 module is submitted, and its contents are not public.

**Q: Why does X25519MLKEM768 put ML-KEM first when the other two hybrids put ECDH first?**

RFC 10024, in its section on regulatory context (section 5), reads SP 800-56C Rev. 2 as requiring the first of two concatenated secrets to come from an approved scheme. X25519 is not one, so ML-KEM-768 comes first and must be certified; in the NIST-curve groups the certified ECDH secret comes first instead. NIST IR 8547 announces a revision of SP 800-56C that will allow either order.

**Q: Do the ML-KEM self-tests run when the library is loaded?**

No. The load-time constructor runs the integrity HMAC and the fast KATs. The ML-KEM-512 KATs run once, the first time the process uses ML-KEM. Separately, a PCT runs after every key generation in a FIPS build. Any failure aborts the process by default; the failure callback of a static build is the exception.

**Q: Where is an ML-KEM public key received from a peer validated?**

Not at import: the C raw-key constructor and `EncapsulationKey::new` in Rust check the length and copy the bytes. The FIPS 203 modulus check runs inside encapsulation, which returns an error for a bad key. To reject a key earlier, call `EVP_PKEY_public_check`.

**Q: A team must meet CNSA 2.0 and uses aws-lc-rs. What should it check?**

Three points:

- **The TLS group list.** Name SecP384r1MLKEM1024, or MLKEM1024 if the profile requires pure PQ, explicitly; the default offers X25519MLKEM768 first.
- **The signature parameter set.** Use `ML_DSA_87_SIGNING`, which signs with an empty context string.
- **The certificate.** The `fips` feature builds the uncertified 4.x module, and no issued certificate covers ML-DSA, so ML-DSA, and any ML-KEM use through aws-lc-rs 1.19.0, depend on the 4.0 validation. ML-KEM-1024 itself is approved in the 3.1.0 certificates.

## Gaps

The points below were not settled by the sources read for this article.

| Gap | Why it matters | What to read or verify |
|-----|----------------|------------------------|
| No source states whether a FIPS 140-3 validation counts a `libssl` session on X25519MLKEM768 as approved key establishment. | RFC 10024 supports the ML-KEM-first order and NIST IR 8547 allows a FIPS 203 secret in the composite mode, but the AWS-LC 3 security policy only says the module provides KEM functionality for an external application's approved KEM. | The security policy's key-establishment section, and the operator's CMVP lab or compliance team, as `FIPS.md` advises. |
| The security policy does not mention the `AWSLC_FIPS_FAILURE_CALLBACK` build. | A build whose failures return instead of aborting may not match the validated error state. | The [#5314 security policy](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/policydocs/140sp5314.pdf), section 10.4, and the compliance team. |
| The algorithm list of the AWS-LC-FIPS 4.0 module is not public. | Whether and when ML-DSA becomes FIPS-approved depends on it. | The CMVP Modules In Process list on [csrc.nist.gov](https://csrc.nist.gov/projects/cryptographic-module-validation-program), and the 4.0 security policy once issued. |
| Validation dates of #4816, #5429 and #5146 were not read. | The certificate table gives no date for them. | The certificate links in [`FIPS.md`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/FIPS.md). |
| The ML-KEM and ML-DSA import READMEs say only C code is imported, but both trees contain AArch64 and x86_64 back ends that the importers copy. | Which code runs, and which proofs apply, depends on it. | [`ml_kem/README.md`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/ml_kem/README.md) and [`ml_dsa/README.md`](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/ml_dsa/README.md), against the `*_native_backend.h` headers and both `importer.sh` scripts. |
| The CBMC and HOL Light proofs are not in AWS-LC, and the SAW/NSym coverage of ML-KEM and ML-DSA is not shown. | The scope of the formal-verification claims rests on other repositories. | [mlkem-native at `d1b2fe7`](https://github.com/pq-code-package/mlkem-native/tree/d1b2fe782888bdb761a50336012923180be7f502), [mldsa-native at `834a90d`](https://github.com/pq-code-package/mldsa-native/tree/834a90d5e846ffa1e1611bd24e160bb2e9b86d35), [aws-lc-verification](https://github.com/awslabs/aws-lc-verification). |
| `aws-lc-sys` and `aws-lc-fips-sys` build `4378134` and `feb4ad9`, which were not read. | Behaviour may differ in the code a Rust build compiles. | [AWS-LC at `4378134`](https://github.com/aws/aws-lc/tree/4378134b6206a0a0fa62f31367d0729ca0780e4c) and [at `feb4ad9`](https://github.com/aws/aws-lc/tree/feb4ad953678b41b75bb46b672c3c9cef4e73faf). |
| The aws-lc-rs README maps the 3.0.x module to versions 1.12.0 up to (not including) 1.18.0; the certificates name 3.1.0. | A team pinning for the certified module needs the exact branch built. | The `aws-lc-fips-sys` submodule pin in older [aws-lc-rs](https://github.com/aws/aws-lc-rs) releases, against the [#5314 security policy](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/policydocs/140sp5314.pdf). |
| The CNSA 2.0 TLS profile draft cited by the NSA advisory was not read. | It may require pure ML-KEM-1024 rather than SecP384r1MLKEM1024. | [draft-becker-cnsa2-tls-profile](https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/). |
| The release tag matching 5.15.0 at `4eecb79`, and the release in which each post-quantum feature first shipped, were not confirmed. | "Since which version" questions stay open. | The [AWS-LC releases page](https://github.com/aws/aws-lc/releases). |
| The FIPS 140-3 and SP 800-56C pages on CSRC could not be opened while this article was checked. | The "first secret" rule is taken from RFC 10024's summary of SP 800-56C Rev. 2, not from SP 800-56C itself; NIST IR 8547 announces a revision allowing either order. | [FIPS 140-3](https://csrc.nist.gov/pubs/fips/140-3/final), [SP 800-56C Rev. 2](https://csrc.nist.gov/pubs/sp/800/56/c/r2/final). |

## References

### Analyzed source

- [aws/aws-lc](https://github.com/aws/aws-lc) — analyzed at commit [`4eecb79328b6dcd58f7b824c44bf332c8acbe5c1`](https://github.com/aws/aws-lc/tree/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1) (version string 5.15.0; no tag could be confirmed on this shallow clone), 2026-12-04
- [aws/aws-lc-rs](https://github.com/aws/aws-lc-rs) — analyzed at commit [`b4606001f381ac3a344f0ba189e443b9dcd0a733`](https://github.com/aws/aws-lc-rs/tree/b4606001f381ac3a344f0ba189e443b9dcd0a733) (aws-lc-rs 1.19.0, aws-lc-sys 0.48.0, aws-lc-fips-sys 0.14.5; no tag confirmed), 2026-12-04
- Vendored in AWS-LC: [mlkem-native v2.0.0](https://github.com/pq-code-package/mlkem-native/tree/d1b2fe782888bdb761a50336012923180be7f502) and [mldsa-native v2.0.0](https://github.com/pq-code-package/mldsa-native/tree/834a90d5e846ffa1e1611bd24e160bb2e9b86d35)

### Standards and specifications

- [FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard](https://csrc.nist.gov/pubs/fips/203/final), NIST, August 2024
- [FIPS 204, Module-Lattice-Based Digital Signature Standard](https://csrc.nist.gov/pubs/fips/204/final), NIST, August 2024
- [FIPS 140-3, Security Requirements for Cryptographic Modules](https://csrc.nist.gov/pubs/fips/140-3/final), NIST
- [SP 800-56C Rev. 2, Recommendation for Key-Derivation Methods in Key-Establishment Schemes](https://csrc.nist.gov/pubs/sp/800/56/c/r2/final), NIST
- [RFC 10024, Post-Quantum Traditional (PQ/T) Hybrid Key Agreement Mechanisms for TLS 1.3](https://www.rfc-editor.org/rfc/rfc10024.html), IETF, August 2026
- [draft-connolly-tls-mlkem-key-agreement, ML-KEM post-quantum key agreement for TLS 1.3](https://datatracker.ietf.org/doc/draft-connolly-tls-mlkem-key-agreement/), IETF draft
- [draft-ietf-tls-mldsa, use of ML-DSA in TLS 1.3](https://datatracker.ietf.org/doc/draft-ietf-tls-mldsa/), IETF draft
- [draft-becker-cnsa2-tls-profile, CNSA 2.0 profile for TLS 1.3](https://datatracker.ietf.org/doc/draft-becker-cnsa2-tls-profile/), IETF draft

### Validation and guidance

- [CMVP certificate #4631](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/4631), [#5298](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5298) and [#5314](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5314), NIST — validated 2023-10-06, 2026-06-03 and 2026-06-05, accessed 2026-12-04
- [AWS-LC 3 Cryptographic Module (static) security policy](https://github.com/aws/aws-lc/blob/4eecb79328b6dcd58f7b824c44bf332c8acbe5c1/crypto/fipsmodule/policydocs/140sp5314.pdf), version 1.2, 20 May 2026, copy stored in the AWS-LC repository
- [NIST IR 8547, Transition to Post-Quantum Cryptography Standards](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf), NIST, October 2026
- [Immediate Actions to Push Toward Post-Quantum](https://media.defense.gov/2026/Dec/01/2004039413/-1/-1/0/CSA_Immediate_Actions_Push_Toward_PQC.PDF), NSA cybersecurity advisory, December 2026
- [Post-quantum updates to our TLS guidance](https://www.ncsc.gov.uk/blogs/post-quantum-updates-to-our-tls-guidance), UK NCSC, 15 October 2026

### Related articles

- [ML-KEM — The Module-Lattice Key-Encapsulation Standard (FIPS 203)]({{site.url_complet}}/2026/06/29/ml-kem-fips-203-post-quantum-key-encapsulation/)
- [ML-DSA — The Module-Lattice Digital Signature Standard (FIPS 204)]({{site.url_complet}}/2026/06/29/ml-dsa-fips-204-post-quantum-signatures/)
- [Post-Quantum Cryptography in 2026 — The Algorithms, What They Do and Who Deploys Them]({{site.url_complet}}/2026/10/29/post-quantum-cryptography-algorithms-overview/)
- [ML-DSA in Rust — Inside the Quantus qp-rusty-crystals Implementation]({{site.url_complet}}/2026/08/25/ml-dsa-rust-implementation-quantus/)
- [TLS 1.3 - Overview]({{site.url_complet}}/2024/11/04/TLS1.3-overview/)
- [Post-Quantum Migration Deadlines by Country - What Each Issuer Requires and When]({{site.url_complet}}/2026/12/04/post-quantum-migration-deadlines-by-country/)
