---
layout: post
title: "Merkle DAGs(IPFS, GIT) - Overview"
date: 2025-04-09
last_modified_at: 2026-12-03
lang: en
locale: en-GB
categories: blockchain programmation
tags: ipfs merkle-tree merkle-dag dag graph git
description: "What a Merkle DAG is and how Git and IPFS use it: content addressing, object hashing, deduplication and the DAG-PB node format, with benefits and limits."
image: /assets/article/cryptographie/merkle-tree/merkle-dag-deduplication.png
isMath: false
---

A Merkle Directed Acyclic Graph (Merkle DAG) is a data structure that combines the principles of a **Merkle tree** and a **Directed Acyclic Graph (DAG)**. It is used in distributed systems, version control,  and content-addressable storage systems.

The main examples are:

-  **Git** which use them to efficiently store the repository history in a way that enables de-duplicating the objects and detecting conflicts between branches.
- [IPFS](https://ipfs.tech)  which uses a Merkle DAG to implement a peer-to-peer content delivery network.
-  In distributed databases like [Dynamo](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf), Merkle trees, not DAGs, are used for efficient comparison and reconciliation of the state between replicas.

This article delves into the mechanics, applications, and advantages of Merkle DAGs.

Reference: [Merkle-DAGs meet CRDTs](https://hector.link/presentations/merkle-crdts/merkle-crdts.pdf)

[TOC]

## What you need to know first

The article explains Merkle trees and DAGs itself, but it relies on a few neighbouring concepts that it uses without defining them.

- **Collision resistance**: a cryptographic hash function is collision resistant when nobody can find two different inputs with the same hash. Content addressing depends on this property, since one hash must stand for one content only. Git still uses SHA-1 by default, whose collision resistance was broken in 2017, and has added a SHA-256 object format.
- **Git object model**: Git stores everything as objects named by their hash. Blobs hold file contents, trees list blobs and subtrees, and a commit points to one root tree, to its parent commits and to metadata such as the author and the message; see [Most useful commands with git]({{site.url_complet}}/2024/04/15/git-cheatsheet/) for the everyday commands.
- **UNIX directory entries and inodes**: in a UNIX filesystem, an inode stores a file's data and attributes, and a directory is a list of entries mapping names to inodes. The article uses this as the analogy for Git's trees and blobs.
- **Location addressing and content addressing**: a URL names where data is stored, so the same data on two servers has two names. Content addressing names data by its hash instead, so any peer holding it can serve it and the receiver can check it, which is the model IPFS builds on.
- **CRDT (Conflict-free Replicated Data Type)**: a data type replicated on several nodes that can be updated independently and always converges to the same state when the replicas merge. The IPFS section mentions Merkle-CRDTs, which use a Merkle DAG to sync such replicas.

------

## Merkle DAG Concepts

### Understanding Merkle DAGs

#### Merkle Trees

A Merkle tree is a cryptographic data structure in which every leaf node contains a hash of a data block, and every non-leaf node contains the hash of its child nodes. The root hash serves as a compact representation of the entire data structure, ensuring data integrity and enabling efficient verification.

Real formats add details to this picture. Certificate Transparency prefixes leaves with `0x00` and inner nodes with `0x01`, so that an inner node can never be presented as a leaf; see [How Certificate Transparency and Sigstore Keep a Log Honest]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/). Smart contracts that skip this separation can accept an inner node as a claim, as shown in [Auditing Merkle Proofs in Solidity]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/).

Schema from [Wikipedia](https://en.wikipedia.org/wiki/Merkle_tree)

![Binary hash tree in which each leaf hashes a data block and each inner node hashes its two children up to the top hash]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/wikipedia_hash_hree.png)

#### Directed Acyclic Graph (DAG)

A DAG is a graph with directed edges and no cycles. This structure is ideal for representing systems where dependencies flow in a single direction, such as task scheduling, data pipelines, and blockchain.

In DAGs, several branches can re-converge or, in other words, a node can have several parents.

#### Merkle DAG

A Merkle DAG merges these concepts by organizing data into a graph where nodes represent data blocks, and edges represent hashes. Unlike a pure tree structure, a DAG allows nodes to have multiple parent nodes, making it more versatile and efficient for certain applications.

Merkle DAGs are similar to Merkle trees, but there are no balance requirements, and every node can carry a payload. 

Reference: [docs.ipfs.tech  - merkle-dag](https://docs.ipfs.tech/concepts/merkle-dag/)

------

### Key Properties of Merkle DAGs

1. **Content Addressability**
   Each node in a Merkle DAG is identified by its cryptographic hash, which uniquely represents its content. This ensures that nodes with identical content have the same identifier, reducing redundancy.
2. **Immutability**
   Once a node is added to the Merkle DAG, its hash, and by extension its position in the graph, cannot change without altering its entire lineage. This property ensures data integrity.
3. **Efficient Verification**
   Like Merkle trees, Merkle DAGs allow for efficient proof and verification processes. Verifying the integrity of a single node or file requires only the hashes along its path to the root.
4. **Deduplication**
   Since nodes are content-addressable, identical data is represented by the same node, which eliminates unnecessary duplication and optimizes storage.

------

### Applications of Merkle DAGs

1. **Version Control Systems**
   Git, a popular version control system, uses a kind of Merkle DAG to manage and track file changes. Each commit in Git is a node, and the connections between nodes represent the history and relationships of changes.

   See [Understanding Merkle Trees](https://medium.com/geekculture/understanding-merkle-trees-f48732772199)

2. **Content-Addressable Storage**
   Systems like the InterPlanetary File System (IPFS) utilize Merkle DAGs to store and retrieve files. By breaking files into smaller chunks and linking them in a DAG, IPFS ensures deduplication and enables fast, decentralized access.

3. **Data Synchronization**
   Distributed databases and file-sharing protocols leverage Merkle DAGs for efficient synchronization. Changes can be detected and propagated by comparing hash paths.
   Amazon's [Dynamo paper](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf) (SOSP 2007) describes the mechanism with Merkle trees for replica anti-entropy: "if the hash values of the root of two trees are equal, then the values of the leaf nodes in the tree are equal and the nodes require no synchronization". Otherwise the replicas exchange the hashes of the children and descend until they find the keys that are out of sync.

----

## Examples

### Git

Git stores content in a manner similar to a UNIX filesystem, but a bit simplified. 

All the content is stored as tree and blob objects, with:

- `trees` corresponding to UNIX directory entries
- `blobs` corresponding more or less to inodes or file contents. 

A single tree object contains one or more entries, each of which is the SHA-1 hash of a blob or subtree with its associated mode, type, and filename.

#### How Git names an object

An object's name is not the hash of its content alone. [Pro Git](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) (section 10.2) shows that Git first builds a header: the object type, a space, the size of the content in bytes, and a null byte. It then hashes the header followed by the content with SHA-1:

```text
object name = SHA-1("blob " || size || 0x00 || content)
```

The book's two examples can be checked with any SHA-1 implementation:

| Content | Hashed bytes | Object name |
|---|---|---|
| `test content` followed by a newline (13 bytes) | `blob 13\0test content\n` | `d670460b4b4aece5915caf5c68d12f560a9fe3e4` |
| `what is up, doc?` (16 bytes) | `blob 16\0what is up, doc?` | `bd9dbf5aae1a3862dd1526723246b20206e5fc37` |

```python
import hashlib
content = b"what is up, doc?"
print(hashlib.sha1(b"blob %d\x00" % len(content) + content).hexdigest())
# bd9dbf5aae1a3862dd1526723246b20206e5fc37
```

The type in the header keeps a blob, a tree and a commit with the same bytes from sharing a name, which is the same role the leaf and node prefixes play in Certificate Transparency. Trees and commits are named the same way, over their own serialised content, so a commit's name covers its root tree and, through it, every file.

 For example, a project where the most-recent tree looks something like:

```bash
git cat-file -p master^{tree}
```

```console
100644 blob a906cb2a4a904a152e80877d4088654daad0c859      README
100644 blob 8f94139338f9404f26296befa88755fc2598c289      Rakefile
040000 tree 99f1a6d12cb4b6f19c8655fca46c3ecf317074e0      lib
```

The `master^{tree}` syntax specifies the tree object that is pointed to by the last commit on your `master` branch. 

Notice that the `lib` subdirectory isn’t a blob but a pointer to another tree:

```bash
git cat-file -p 99f1a6d12cb4b6f19c8655fca46c3ecf317074e0
```

```console
100644 blob 47c6340d6459e05787f644c2447d2595f5d3a54b      simplegit.rb
```



The resulting tree will be the following:



![Git data model: the root tree points to the README and Rakefile blobs and to the lib tree, which points to the simplegit.rb blob]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/git-scm-data-model-1.png)

Another example:

Here, the hash is also present in the schema

![Git data model with the object hashes shown on each tree and blob]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/git-scm-data-model-2.png)

Reference:

- [blog.devgenius.io - GIT Internals](https://blog.devgenius.io/git-internals-347ec16ba507)
- [git-scm - Git Internals - Git Objects](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)
- [Understanding Merkle Trees](https://medium.com/geekculture/understanding-merkle-trees-f48732772199)

### IPFS

A Merkle DAG in IPFS is a DAG where each node has an identifier called a CID, and this is the result of hashing the node's contents with a cryptographic hash function such as SHA-256. The contents are any opaque payload carried by the node and the list of identifiers of its children.

- Merkle DAGs can only be constructed from the leaves, that is, from nodes without children. 
- Parents are added after children because the children's identifiers must be computed in advance to be able to link them.
- Every node in a Merkle DAG is the root of a (sub)Merkle DAG itself, and this subgraph is *contained* in the parent DAG.

- Merkle DAGs are *self-verified* structures. The CID of a node is univocally linked to the contents of its payload and those of all its descendants. Thus two nodes with the same CID univocally represent exactly the same DAG. This will be a key property to efficiently sync Merkle-CRDTs (Conflict-free Replicated Data Types) without having to copy the full DAG, as exploited by systems like IPFS.

#### What an IPFS node contains

The node format behind most IPFS file data is DAG-PB, an IPLD codec based on Protocol Buffers. Its [specification](https://ipld.io/specs/codecs/dag-pb/spec/) defines a node as two fields:

- `Links`: a list of links; each link holds `Hash`, the binary CID of the target, an optional `Name`, and `Tsize`, the cumulative size of the target;
- `Data`: opaque bytes, such as a file chunk or a directory description.

When encoding, the links "must be sorted in ascending order by their Name values, which are compared by bytes rather than as strings". The order is fixed so that the same directory always serialises to the same bytes, and therefore to the same CID.

### Example

This example came from [proto.school/merkle-dags/07](https://proto.school/merkle-dags/07)

For an example of small-scale data duplication, consider the use case of tracking changes to files in a directory over time, which is often called *versioning*.

We have this dag, constructed from a file directory `pics`which contain two folders inside: `fish`and `cats`.

One change we could make to this directory is to delete the "fish" directory, replacing it with a directory called "dogs". Since it is not possible to remove a directory, these change will create a new DAG, representing an updated state of the directory. 

However, all of the nodes representing the "cats" directory and its files are common to both DAGs. Therefore, we can reuse them, as depicted below, where:

- The orange nodes represent nodes that are only used in the original DAG,
- The green nodes represent those that are common to both, 
- and the blue nodes represent the extra nodes needed for the new state.

Schema from [proto.school/merkle-dags/07](https://proto.school/merkle-dags/07)

![Two versions of the pics directory DAG sharing the unchanged cats nodes: orange nodes only in the old DAG, green nodes shared, blue nodes only in the new one]({{site.url_complet}}/assets/article/cryptographie/merkle-tree/merkle-dag-deduplication.png)

Reference: [IPFS Merkle Directed Acyclic Graphs](https://docs.ipfs.tech/concepts/merkle-dag/), [proto.school - Anatomy of a CID](https://proto.school/anatomy-of-a-cid/01)

See also [IPFS - Lesson: Turn a File into a Tree of Hashes](https://dweb-primer.ipfs.io/ipfs-dag/files-as-dags)

------

### Advantages of Merkle DAGs

- **Scalability**: Merkle DAGs handle large datasets effectively, making them suitable for distributed and decentralized systems.
- **Data Integrity**: The hash function used ensures tamper-proof data since any modification of the data will result in a different hash.
- **Efficient Updates**: Partial updates to the structure require rehashing only affected nodes, reducing computational overhead.
- **Decentralization**: Content addressability and deduplication enable decentralized storage and retrieval.

------

### Challenges and Limitations

While Merkle DAGs are powerful, they are not without challenges:

1. **Complexity**: The implementation and management of Merkle DAGs can be more complex compared to simpler data structures or a traditional Merkle Tree.
2. **Storage Overhead**: Storing a hash (CID) for every node and every link adds overhead compared to storing the raw data alone; a classic Merkle tree pays a similar cost for its node hashes.

## Annex

### Key Terms

| Term | Definition |
|------|------------|
| **Cryptographic hash** | A function that maps data to a fixed-size digest, so that any modification of the data gives a different hash. |
| **Merkle tree** | A tree in which every leaf holds the hash of a data block and every non-leaf node holds the hash of its children. |
| **Root hash** | The hash at the top of a Merkle tree or DAG, a compact representation of the whole structure. |
| **DAG** | Directed Acyclic Graph: a graph with directed edges and no cycles, in which a node can have several parents. |
| **Merkle DAG** | A DAG whose nodes are data blocks linked by hashes, with no balance requirement and a payload allowed on every node. |
| **Content addressing** | Identifying a node by the hash of its content, so identical content always gets the same identifier. |
| **CID** | Content Identifier: the IPFS identifier of a node, obtained by hashing its payload and the list of its children's identifiers. |
| **Deduplication** | Storing identical data only once, because content-addressed nodes with the same content are the same node. |
| **Blob** | The Git object that holds a file's contents, roughly equivalent to an inode. |
| **Tree object** | The Git object that lists blobs and subtrees by hash, together with their mode, type and filename. |
| **Commit** | A Git node in the history DAG, whose links to earlier commits record how the changes relate. |
| **Merkle-CRDT** | A replicated data type synced through a Merkle DAG, where equal CIDs let two replicas skip the parts they already share. |
| **IPFS** | The InterPlanetary File System, a peer-to-peer content delivery network that splits files into chunks linked in a Merkle DAG. |

## References

### Papers and specifications

- G. DeCandia et al., [Dynamo: Amazon's Highly Available Key-value Store](https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf), SOSP 2007 (section 4.7, replica synchronization).
- IPLD, [DAG-PB codec specification](https://ipld.io/specs/codecs/dag-pb/spec/).
- S. Chacon and B. Straub, [Pro Git, section 10.2 Git Objects](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects).

### IPFS

- [Merkle-DAGs meet CRDTs](https://hector.link/presentations/merkle-crdts/merkle-crdts.pdf)
- [IPFS Merkle Directed Acyclic Graphs](https://docs.ipfs.tech/concepts/merkle-dag/), [proto.school - Anatomy of a CID](https://proto.school/anatomy-of-a-cid/01)
- [IPFS - Lesson: Turn a File into a Tree of Hashes](https://dweb-primer.ipfs.io/ipfs-dag/files-as-dags)
- [proto.school/merkle-dags/07](https://proto.school/merkle-dags/07)
- [proto.school - Anatomy of a CID](https://proto.school/anatomy-of-a-cid/01)

### Git

- [blog.devgenius.io - GIT Internals](https://blog.devgenius.io/git-internals-347ec16ba507)
- [git-scm - Git Internals - Git Objects](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects)
- [Understanding Merkle Trees](https://medium.com/geekculture/understanding-merkle-trees-f48732772199)

### Related articles

- [How Certificate Transparency and Sigstore Keep a Log Honest - Checkpoints, Proofs and Witnesses]({{site.url_complet}}/2026/12/02/certificate-transparency-sigstore-log-honesty/)
- [Auditing Merkle Proofs in Solidity - How Airdrops and Bridges Accept Forged Claims]({{site.url_complet}}/2026/12/02/merkle-proofs-solidity-airdrop-audit/)
- [Reading Ethereum State Without Trusting the RPC - eth_getProof Step by Step]({{site.url_complet}}/2026/12/02/eth-getproof-state-verification-step-by-step/)
- [OpenZeppelin v5 Data - Overview]({{site.url_complet}}/2025/07/29/openzeppelin-data-structure/)
- [Merkle Tree Variants - What Each Design Changes and Why]({{site.url_complet}}/2026/12/03/merkle-tree-variants-glossary/)
