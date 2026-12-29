---
layout: post
title: "Cyfrin First Fight 39 - Hawk High"
date: 2025-07-11
last_modified_at: 2026-12-29
lang: en
locale: en-GB
categories: solidity blockchain
tags: ctf cyfrin first-fight
series: cyfrin-first-fight
description: "Cyfrin First Fight 39 (Hawk High) findings: a broken UUPS upgrade, wrong teacher pay, an unchanged bursary, a storage collision and a missing session check."
image: /assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-39-hawk-high-mindmap.png
isMath: false
isMermaid: true
---

Welcome to **Hawk High**, enroll, avoid bad reviews, and graduate!!!

You have been contracted to review the upgradeable contracts for the Hawk High School which will be launched very soon.

These contracts utilize the UUPSUpgradeable library from OpenZeppelin.

At the end of the school session (4 weeks), the system is upgraded to a new one.



This article describes the [First Fight 39](https://codehawks.cyfrin.io/c/2025-05-hawk-high) from Cyfrin.

The code is available on [GitHub](https://github.com/CodeHawks-Contests/2025-05-hawk-high).

[TOC]

## What you need to know first

The findings below rely on a few Solidity mechanisms of upgradeable contracts that the article uses without explaining them.

- **Proxy pattern**: an upgradeable contract is split into a proxy, which holds the storage and the funds, and an implementation contract, which holds the code; the proxy forwards every call to the implementation with `delegatecall`, so the code runs against the proxy's storage. Upgrading means changing the implementation address stored in the proxy. The site's [proxy contracts summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/) describes the OpenZeppelin variants.
- **UUPS (ERC-1822)**: in the Universal Upgradeable Proxy Standard, the upgrade function lives in the implementation rather than in the proxy. OpenZeppelin's `UUPSUpgradeable` exposes `upgradeToAndCall` and requires the contract to override the internal `_authorizeUpgrade` hook to restrict who can upgrade; finding H-02 (broken upgrade logic) is about a contract whose own upgrade function never calls `upgradeToAndCall`, so the implementation address is never changed.
- **Storage layout and slot ordering**: Solidity assigns state variables to storage slots in declaration order, and a mapping or a dynamic array takes one slot of its own. A new implementation must keep the previous variables in the same order, otherwise its variables read and write the slots of different old ones, which is the storage collision of finding M-03 (`LevelTwo` against `LevelOne`). [ERC-7201](https://eips.ethereum.org/EIPS/eip-7201) namespaced storage is one way to avoid it.
- **Fixed-point percentages**: Solidity has no decimals, so a percentage is stored as an integer scaled by a `PRECISION` constant and applied as `amount * RATE / PRECISION`. The wage split (5% for the principal, 35% for the teachers) is computed this way, and finding H-01 (pay per teacher) is an error in that formula.
- **Specification invariants**: the contest lists invariants, properties the code must always respect, such as "remaining 60% should reflect in the bursary after upgrade". Findings M-04 (bursary not updated) and M-02 (upgrade before the session ends) are cases where the code breaks one of these stated invariants rather than a generic vulnerability class.
- **Foundry cheatcodes**: the proof of concept uses Foundry's `vm.startPrank` and `vm.stopPrank` to send the enclosed calls from a chosen address, here the principal adding teachers.



## Description

- Actors

  - `Principal`: In charge of hiring/firing teachers, starting the school session, and upgrading the system at the end of the school session. Will receive 5% of all school fees paid as his wages. can also expel students who break rules.
  - `Teachers`: In charge of giving reviews to students at the end of each week. Will share in 35% of all school fees paid as their wages.
  - `Student`: Will pay a school fee when enrolling in Hawk High School. Will get a review each week. If they fail to meet the cutoff score at the end of a school session, they will be not graduated to the next level when the `Principal` upgrades the system.

  ### Invariants

  - A school session lasts 4 weeks
  - For the sake of this project, assume USDC has 18 decimals
  - Wages are to be paid only when the `graduateAndUpgrade()` function is called by the `principal`
  - Payment structure is as follows:
    - `principal` gets 5% of `bursary`
    - `teachers` share of 35% of bursary
    - remaining 60% should reflect in the bursary after upgrade
  - Students can only be reviewed once per week
  - Students must have gotten all reviews before system upgrade. System upgrade should not occur if any student has not gotten 4 reviews (one for each week)
  - Any student who doesn't meet the `cutOffScore` should not be upgraded
  - System upgrade cannot take place unless school's `sessionEnd` has reached

## Valid submissions



### M-04. bursary is not updated in graduateAndUpgrade (Heigt

My severity: Medium

#### Summary

The bursary is not updated in graduateAndUpgrade.

As the result, the following specification is not respected
"remaining 60% should reflect in the bursary after upgrade"

#### Vulnerability Details

Forget to update a storage variable

#### Impact

bursary will store an incorrect amount

#### Recommendations

Update bursary at the end of the function by soustracting the amount transferred to the teaacher and the principal



### H-02. LevelOne UUPS upgrade logic is broken

#### Summary

The function`graduateAndUpgrade `does not allow updating the address of a UUPS proxy implementation

#### Vulnerability Details

The function to upgrade a proxy with the Openzeppelin library UUPS is `upgradeToAndCall`. This function calls `_authorizeUpgrade`to check the access control.

If the principal upgrade the contract LevelOne by calling this function, the contract UUPS will be upgrade to LevelTwo without calling the function `graduateAndUpgrade`

If the principal calls instead `graduateAndUpgrade`

This will not change the implementation that the UUPS proxy points to, since `_authorizeUpgrade` does not change the implementation address stored in the proxy.

Reference: https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/proxy/utils/UUPSUpgradeable.sol#L86

#### Impact

It is not possible to upgrade the proxy while calling the `graduateAndCall` function

#### Tools Used

Manual analysis

#### Recommendations

- Set the function `graduateAndUpgrade`internal instead of public
- Call the function `graduateAndUpgrade`inside the function `_authorizeUpgrade`

### H-01. Incorrect pay per Teacher calculation in graduateAndUpgrade

#### Summary

The function graduateAndUpgrade`don't compute correctly the pay for each teacher.

As a result:

- The function will revert if there are more teachers that what the contract can pay with the wrong calculation
- Teacher will not receive the correct amount if the function does not revert

#### Vulnerability Details

The amount for each teacher is computer as following:

uint256 payPerTeacher = (bursary * TEACHER_WAGE) / PRECISION;

But this does not account the number of teachers in the calcul.

POC

Update the test as following to add more teachers

```solidity
function _teachersAdded() internal {
        vm.startPrank(principal);
        levelOneProxy.addTeacher(alice);
        levelOneProxy.addTeacher(bob);
        levelOneProxy.addTeacher(address(0x5));
        levelOneProxy.addTeacher(address(0x6));
        vm.stopPrank();
    }
```



#### Impact

High since this impact the fund distributed.

#### Tools Used

Manual analysis + Foundry + ChatGPT (for the recommandation)

#### Recommendations

Include the number of teacher in the calculation, here a simplist example:

```solidity
uint256 payPerTeacher = (bursary * TEACHER_WAGE) / (PRECISION * numberOfTeachers);
```

### M-03. LevelTwo has storage collisions with levelOne

#### Summary

In level two, it misses two storage variable `reviewCount`and `lastReviewTime`

As a result, the two following variables `listOfStudents` and `listOfTeachers` will use their variable slots.

```solidity
 mapping(address => bool) public isTeacher;
    mapping(address => bool) public isStudent;
    mapping(address => uint256) public studentScore;
    /**
    @audit miss: reviewCount & lastReviewTime
     */
    address[] listOfStudents;
    address[] listOfTeachers;
```



#### Vulnerability Details

`listOfStudents` and `listOfTeachers` will take the slots used by `reviewCount` and `lastReviewTime` in LevelOne. The base slot of a mapping stays empty (its entries live at `keccak256(key . slot)`), while the base slot of a dynamic array holds its length. In LevelTwo, the two arrays therefore read their length from the empty mapping slots and appear empty, and the student and teacher lists written by LevelOne, whose lengths sit two slots further, are no longer reachable. See [Solidity docs - Layout of State Variables in Storage](https://docs.soliditylang.org/en/latest/internals/layout_in_storage.html).

#### Impact

It is not possible to use`reviewCount`and `lastReviewTime`inside LevelTwo.
The impact is low since the logic inside levelTwo is minimalst

#### Tools Used

Manual analysis

#### Recommendations

Add the missing variables or implement ERC-7201 to manage storage variable: https://eips.ethereum.org/EIPS/eip-7201

### M-02. System can be upgraded even if the session is not finished (Low)

#### Summary

The function to upgrade the system `graduateAndUpgrade `does not check if the session (`sessionEnd`) is terminated.

As a result, the principal can perform an upgrade even if the session is not finished

#### Vulnerability Details

As a result, the following specification is not respected
*System upgrade cannot take place unless school's* *`sessionEnd`* *has reached*

#### Impact

#### Tools Used

Foundry / static analysis

#### Recommendations

Revert in the function ``graduateAndUpgrade` if block.timestamp is < sessionEnd

### L-02.The principal can add himself as a teacher

#### Summary

The principal can add himself as a teacher by calling 'addTeacher`

#### Vulnerability Details

Contrary to `enroll`, the function does not revert if the argument `_teacher`is the principal address.

#### Impact

The princiapl will receive a part of the fees distributed to teacher in `graduateAndUpgrade`

The impact is low because even if the function revert, the principal can still bypass the check by providing another address managed by him.

#### Tools Used

Manual analysis

#### Recommendations

Add the same check as for `enroll`

> if (msg.sender == principal) {
> revert HH__NotAllowed();
> }

## Missed submissions

## Conclusion

The six valid submissions of this First Fight come from three sources: the upgrade path of a UUPS contract, the wage formula, and checks that the specification requires and the code leaves out.

- **H-02.** `graduateAndUpgrade` calls `_authorizeUpgrade`, which only applies access control and does not change the implementation address stored in the proxy; only `upgradeToAndCall` upgrades the proxy, and calling it directly skips `graduateAndUpgrade`.
- **H-01.** `payPerTeacher = (bursary * TEACHER_WAGE) / PRECISION` gives each teacher 35% of the bursary instead of a share of 35%, so the function reverts when there are too many teachers to pay, or pays each teacher the wrong amount.
- **M-04.** `graduateAndUpgrade` does not subtract the wages from `bursary`, which breaks the invariant "remaining 60% should reflect in the bursary after upgrade".
- **M-02.** `graduateAndUpgrade` does not check `sessionEnd`, so the principal can upgrade before the session is finished.
- **M-03.** `LevelTwo` drops three of `LevelOne`'s variables in the contest code, `schoolFees` as well as the two review mappings the finding names, so every later variable sits in a different slot. The student and teacher arrays read their length from empty mapping slots, so the lists written by `LevelOne` become unreachable, and the session end, bursary and cut-off score read the values of other variables. Adding the variables back or using ERC-7201 namespaced storage avoids it.
- **L-02.** `addTeacher` does not reject the principal's address, so the principal can also be paid as a teacher; the impact is low because the principal can use another address of their own anyway.

The diagram summarises the findings as the checks missing on the way from the principal's calls to the failure each one causes.

```mermaid
flowchart TD
    P["Principal calls graduateAndUpgrade"]
    P --> A["No sessionEnd check (M-02)"]
    A --> A1["Upgrade before the session ends"]
    P --> B["payPerTeacher ignores the number of teachers (H-01)"]
    B --> B1["Each teacher owed 35%: revert or wrong pay"]
    P --> C["bursary not reduced after paying wages (M-04)"]
    C --> C1["60% invariant broken"]
    P --> D["_authorizeUpgrade only checks access (H-02)"]
    D --> D1["Proxy still points to LevelOne"]
    L["LevelTwo omits schoolFees, reviewCount and lastReviewTime (M-03)"] --> L1["Storage collision: lists unreachable, later variables shifted"]
    T["addTeacher accepts the principal (L-02)"] --> T1["Principal also paid a teacher wage"]
```

The mindmap below summarizes the article.

![Mindmap of First Fight 39 Hawk High covering the project (school sessions, UUPS upgradeability), the six valid submissions H-01, H-02, M-02, M-03, M-04 and L-02, and the themes of upgrade safety, storage layout and access control]({{site.url_complet}}/assets/article/blockchain/audit/2025-07-11-cyfrin-first-fight-39-hawk-high-mindmap.png)

## Annex

### Key Terms

The table defines the upgradeability terms and the contest's own names that the findings use.

| Term | Definition |
|------|------------|
| **Proxy** | The contract that holds storage and funds and forwards calls with `delegatecall` to an implementation contract whose address it stores. |
| **Implementation** | The contract that holds the logic executed by the proxy; here `LevelOne` is the first implementation and `LevelTwo` its upgrade. |
| **UUPS** | The Universal Upgradeable Proxy Standard, in which the upgrade function lives in the implementation; the contest uses OpenZeppelin's `UUPSUpgradeable`. |
| **`upgradeToAndCall`** | The OpenZeppelin UUPS function that changes the implementation address stored in the proxy, after checking `_authorizeUpgrade`. |
| **`_authorizeUpgrade`** | The internal hook that a UUPS contract overrides to apply access control on upgrades; it does not change the implementation address itself. |
| **Storage slot** | A 32-byte location in contract storage; state variables are assigned to slots in declaration order. |
| **Storage collision** | Two versions of a contract using the same slot for different variables, as when `LevelTwo` omits `schoolFees`, `reviewCount` and `lastReviewTime`. |
| **ERC-7201** | A standard for namespaced storage layouts, proposed in M-03 to manage the storage variables of upgradeable contracts. |
| **Bursary** | The `bursary` variable that accumulates the school fees paid by students and funds the principal's and teachers' wages. |
| **`graduateAndUpgrade`** | The principal's function meant to pay wages and move the system to the next level at the end of the session. |
| **Cut-off score** | The `cutOffScore` a student must reach to be upgraded to the next level. |
| **Invariant** | A property stated in the contest specification that the code must always respect, such as the 5% / 35% / 60% split of the bursary. |

## Frequently Asked Questions

**Q: Who are the actors of Hawk High, and how is the bursary meant to be split?**

The principal hires and fires teachers, starts the session, upgrades the system and can expel students; teachers review students each week; students pay a school fee when they enrol. The specification gives the principal 5% of the bursary, the teachers a shared 35%, and keeps the remaining 60% in the bursary after the upgrade.

**Q: Why does calling `graduateAndUpgrade` leave the proxy on `LevelOne` (H-02)?**

In OpenZeppelin's UUPS implementation, the proxy's implementation address changes only through `upgradeToAndCall`, which calls `_authorizeUpgrade` to check access control. `graduateAndUpgrade` calls `_authorizeUpgrade` directly, and that hook does not write the implementation address, so no upgrade happens. The principal can still upgrade with `upgradeToAndCall`, but then `graduateAndUpgrade` and its wage payments never run.

**Q: What goes wrong with the teacher pay when the principal adds four teachers, as in the proof of concept (H-01)?**

`payPerTeacher` is 35% of the bursary whatever the number of teachers, so four teachers are owed 4 × 35% = 140% of the bursary, before the principal's 5%. The contract cannot pay that much and the transfers revert; with fewer teachers the function may succeed but pays each one the wrong amount. The recommendation divides by `PRECISION * numberOfTeachers`.

**Q: Why does a missing state variable in `LevelTwo` make the student and teacher lists disappear (M-03)?**

Solidity assigns slots in declaration order. In the contest code, `LevelTwo` lacks `schoolFees` as well as the two review mappings, so its two arrays move from slots 10 and 11 to slots 7 and 8, which `LevelOne` used for the `studentScore` and `reviewCount` mappings.

The base slot of a mapping stays empty, while the base slot of a dynamic array holds its length. The arrays therefore read a length of zero, and the lists written by `LevelOne` can no longer be reached.

The same shift reaches the variables declared before the arrays: in `LevelTwo`, the session end reads the old school fee, the bursary reads the old session end, and the token address reads an empty slot.

**Q: Which of the contest's stated invariants do the findings break?**

Two findings break an invariant listed in the specification:

- **M-04** breaks "remaining 60% should reflect in the bursary after upgrade", because `bursary` is never reduced by the wages paid.
- **M-02** breaks "System upgrade cannot take place unless school's `sessionEnd` has reached", because `graduateAndUpgrade` does not compare `block.timestamp` with `sessionEnd`.

H-01 also conflicts with the payment structure, since the teachers' total pay is no longer 35% of the bursary.

**Q: The principal can add themself as a teacher (L-02). Why is that rated low although the principal can collect a teacher's wage?**

Adding the same check as `enroll` would only block the principal's own address. The principal chooses the teachers, so they could add another address they control and receive the wage anyway.

## Gaps

The points below are not settled by the article or its sources, and should be checked before relying on the findings as written.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| M-03 as submitted (Summary and Vulnerability Details, kept verbatim) names two missing variables, says the arrays take the slots of `reviewCount` and `lastReviewTime`, and puts the old lengths two slots further. In the contest code `LevelTwo` also omits `schoolFees`. Laid out from the source: `LevelOne` uses slot 0 for `principal` and `inSession`, 1 `schoolFees`, 2 `sessionEnd`, 3 `bursary`, 4 `cutOffScore`, 5 to 9 the five mappings, 10 `listOfStudents`, 11 `listOfTeachers`, 12 `usdc`; `LevelTwo` uses 0 `principal` and `inSession`, 1 `sessionEnd`, 2 `bursary`, 3 `cutOffScore`, 4 to 6 the three mappings, 7 `listOfStudents`, 8 `listOfTeachers`, 9 `usdc`. The immutable `reviewTime` and the constants take no slot, and OpenZeppelin v5's `Initializable` keeps its state in an ERC-7201 namespace. | The arrays land on the base slots of `studentScore` and `reviewCount`, not `reviewCount` and `lastReviewTime`, and the old lengths sit three slots further. The shift also reaches variables the finding does not name: `LevelTwo`'s `sessionEnd`, `bursary` and `cutOffScore` read `LevelOne`'s `schoolFees`, `sessionEnd` and `bursary`; `isStudent` reads `LevelOne`'s `isTeacher` entries and `studentScore` reads its `isStudent` entries; `usdc` reads an empty slot, so `getSchoolFeesToken` returns the zero address. The Conclusion, the FAQ and the diagram state the corrected layout. | `src/LevelOne.sol` lines 38 to 57 and `src/LevelTwo.sol` lines 11 to 26 in the [contest repository](https://github.com/CodeHawks-Contests/2025-05-hawk-high) (commit `3a72519`, 2025-04-25); confirm with `forge inspect LevelOne storage-layout` and `forge inspect LevelTwo storage-layout`. |
| The `## Missed submissions` section is empty. | The reader cannot see which judged findings the write-up did not report. | List the judged findings from the [CodeHawks contest page](https://codehawks.cyfrin.io/c/2025-05-hawk-high), which could not be opened during this revision (HTTP 429). |
| Finding headings mix the judged identifier with the submitted severity ("M-04 … (Heigt", "My severity: Medium", "M-02 … (Low)"), and the judged severities are not stated. | A reader cannot tell which severity the judges assigned to each finding. | Check each finding's final severity on the [CodeHawks contest page](https://codehawks.cyfrin.io/c/2025-05-hawk-high). |
| The H-01 recommendation was written with ChatGPT's help and is labelled a simplistic example; its behaviour with no teacher is not discussed. | Dividing by `numberOfTeachers` reverts when the list is empty, so the fix may need a guard. | Test the proposed formula with zero, one and four teachers in the contest's Foundry suite. |
| The H-02 reference links `UUPSUpgradeable.sol` on OpenZeppelin's `master` branch at line 86. That line was right for releases v5.0.2 to v5.4.0, which cover the contest period; from v5.5.0 `upgradeToAndCall` starts at line 88. | A link to a moving branch drifts from the code it cites. | Re-point the link to a tagged release, for example [`UUPSUpgradeable.sol` at v5.3.0, line 86](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/v5.3.0/contracts/proxy/utils/UUPSUpgradeable.sol#L86). |
| The M-02 Impact section is empty. | The finding gives no consequence of an early upgrade beyond the broken invariant. | Describe what an early upgrade does to students who have not yet received four reviews. |
| The prerequisites recall background from general knowledge: the proxy pattern, UUPS (ERC-1822), slot ordering and fixed-point percentages. | These statements were added for the reader and were not checked against a source in this article. | Verify them against the [Solidity documentation on storage layout](https://docs.soliditylang.org/en/latest/internals/layout_in_storage.html) and OpenZeppelin's proxy documentation. |

## References

- Cyfrin CodeHawks, [Hawk High contest page](https://codehawks.cyfrin.io/c/2025-05-hawk-high) (not reopened in this revision: HTTP 429).
- CodeHawks, [2025-05-hawk-high contest repository](https://github.com/CodeHawks-Contests/2025-05-hawk-high), `README.md`, `src/LevelOne.sol` and `src/LevelTwo.sol` — undated repository, latest commit `3a72519` of 2025-04-25, accessed 2026-12-29
- OpenZeppelin, [`UUPSUpgradeable.sol` on `master`](https://github.com/OpenZeppelin/openzeppelin-contracts/blob/master/contracts/proxy/utils/UUPSUpgradeable.sol#L86) — undated (moving branch), accessed 2026-12-29
- Solidity documentation, [Layout of State Variables in Storage](https://docs.soliditylang.org/en/latest/internals/layout_in_storage.html) — undated, accessed 2026-12-29
- [ERC-7201: Namespaced Storage Layout](https://eips.ethereum.org/EIPS/eip-7201) — created 2023-06-20, accessed 2026-12-29

### Related articles

- [Programming proxy contracts with OpenZeppelin \| Summary]({{site.url_complet}}/2022/10/31/proxy-contract-summary/)
- [Inside Circle's UpgradableMSCA — A Modular Smart Contract Account Under ERC-6900]({{site.url_complet}}/2026/09/09/circle-upgradable-msca-erc6900/)
- [Three Launchpad Bugs from the Bio Protocol EVM Audits - Units, Donations and Partial Claims]({{site.url_complet}}/2026/09/22/bio-launchpad-evm-audit-findings/)
