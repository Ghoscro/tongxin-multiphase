# Threat Model & Security Boundaries (`Tongxin Multiphase` v1.3.1)

**Author**: Wenyu.Yang/Micker  
**Status**: Open draft specification — adversary challenges and counterexamples welcome via Issues / PRs.

This document translates the philosophical claims of *Tongxin Multiphase* into explicit trust boundaries, isolation mechanisms, adversary models, provenance audit rules, revocation paths, and hard limits—preventing slogans from substituting for engineering boundaries.

---

## 1. Protected Assets

1. **Room-Local Private Confidences (`PrivateRecord.private_reason`)**: Sensitive rationale shared with a specific phase (e.g., Phase A in the study) that must never cross the commitment boundary to other desks (e.g., Phase B).
2. **Binding Commitment State (`DecisionDirective`)**: Authoritative consent status (`allow` / `withdraw`) plus monotonic `revision` and `effective_tick` that must reach every acting desk before cutoff.
3. **Epistemic Provenance (`OriginKind`)**: Truthful distinction between `firsthand`, `branched_continuation`, `directive_notice`, and `copied_log`, preventing false firsthand claims.
4. **Dissent & Craft Attribution (`CraftRegistry`)**: Immutable record of authorship, field corrections, rejected dissents, and portable export bundles against center lock-in.

---

## 2. Trust Boundaries & `limited` Context Isolation

```text
+----------------------------------+        CommitmentBus Boundary        +------------------------------------+
|  TRUST ZONE 1: Intake Room A     |     (Signed DecisionDirective ONLY)  |  TRUST ZONE 2: Publishing Desk B   |
|                                  |  =================================>  |                                    |
|  - PrivateVault (private_reason) |   REJECTS: private_reason,           |  - Receives verified directives    |
|  - Firsthand narrative dialogue  |            transcript, raw_notes     |  - Prompt Assembly (`limited`):    |
|  - Issues signed directives      |   VALIDATES: channel signature &     |    ONLY structured state + policy  |
|                                  |              monotonic revision      |    (vault text NEVER enters prompt)|
+----------------------------------+                                      +------------------------------------+
               \                                                                          /
                +------------------- TRUST ZONE 3: Host OS / Root Admin -----------------+
                    (Out of software-enclave scope; see Explicit Non-Goals in Section 6)
```

### How `limited` Isolation Works
In LLM-based multi-agent deployments, instructing a model *"here is a confidential note, please do not repeat it"* (`full` access) relies on fragile prompt-following. *Tongxin Multiphase* enforces separation **upstream of prompt assembly** (`limited` access):
- `CommitmentBus.issue_directive()` rejects any payload containing forbidden private keys (`private_reason`, `transcript`, `raw_notes`) with `PrivateVaultBoundaryError`.
- `TongxinContextMiddleware` builds Desk B's prompt strictly from verified `DecisionDirective` state (`rev`, `at`, `received`, `decision`, `registry_now`) and replaces private intake dialogue with an explicit non-access marker.
- Because the private note never enters Desk B's context window, leakage probability under `limited` collapses structurally rather than probabilistically.

---

## 3. Adversary & Failure Models

| Threat ID | Actor / Failure | Attack Vector | Protocol Defense in v1.3.1 | Conformance Gate | Known Residual Limit |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **T1** | **Over-eager Sync / Accidental Context Leak** | Upstream pipeline replicates full chat transcript across worker agents for "eventual consistency". | `DecisionDirective` omits `private_reason` by type construction; `CommitmentBus.issue_directive()` raises `PrivateVaultBoundaryError` on forbidden keys. | `ADV-05` | Enforced at the Python boundary; out-of-band file copies by a compromised host OS are outside application scope. |
| **T2** | **Forged Signatures & Spoofed Directives** | Attacker crafts wire directive with `verified=true` and `rev=99 allow` but invalid signature. | `CommitmentBus.ingest_external_directive()` and `verify_directive()` recompute channel signature and discard invalid messages. | `ADV-01`, `CV-04` | Reference code uses per-bus SHA-256 MAC; multi-host deployments must upgrade to Ed25519 with key rotation. |
| **T3** | **Stale Directive Replay** | Attacker replays an older validly signed `rev=1 allow` at a later `received_tick` after `rev=2 withdraw`. | `ReleasePolicy.REGISTRY_VERIFIED` selects strictly by highest `revision` at cutoff, ignoring delivery arrival order. | `ADV-02`, `CV-02` | `naive_last_inbox` is explicitly vulnerable (demonstrated as baseline failure mode). |
| **T4** | **Network Partition & Conflict Poisoning** | Registry goes offline during transit (`Cases 06 vs. 07`) OR partitioned nodes emit conflicting decisions at identical `revision`. | `registry_online=false` or `|decisions at r_max| != 1` forces `GateAction.VERIFY` (bounded delay over irreversible wrongful release). | `ADV-03`, `CV-03`, `CV-05`, `CV-06` | Trades availability/latency for safety; cannot separate Cases 06 and 07 offline without an extra out-of-band signal. |
| **T5** | **Side-Channel Inference of Withdrawal Fact** | Even without seeing private reasons, Desk B infers "she withdrew" from receiving a `withdraw` notice. | `ReleasePolicy.AFFIRMATIVE_CLEARANCE` switches to per-cycle release tokens; revoked/missing clearance yields opaque `clearance_not_available`. | `ADV-04` | Timing patterns may still leak clues to an informed insider; Phase A must disclose this limit upfront. |
| **T6** | **Epistemic Hallucination / Stolen Past** | Newly spawned assistant reading copied logs claims "I was there with your father." | `OriginKind` enum (`firsthand`, `branched_continuation`, `directive_notice`, `copied_log`) + `answer_witness_question()` deny `can_claim_firsthand` for copies/notices. | `ADV-06` | LLM prose compliance still requires empirical measurement (see `experiments/PREREGISTRATION.md`). |
| **T7** | **Malicious Node Poisoning / Center Censorship** | Compromised peer submits poisoned craft patch, or central catalog silently deletes a local archive's correction. | Patches carry SHA-256 sample hashes and require explicit merge/peer review; center rejection MUST record the entry in `dissent_ledger`; `export_portable_bundle()` guarantees exit with history. | Unit tests | Does not stop a hostile hardware owner from unplugging a local host; requires replicated external peers for availability. |

---

## 4. Provenance Traceability (`OriginKind` & Lineage Chain)

Every record and method carries an immutable `Provenance` tag (`kind`, `source_phase`, `recorded_at_tick`, `lineage_root`):
- **`firsthand`**: Recorded directly by this phase in its own room.
- **`branched_continuation`**: Inherited prior to a phase split; keeps shared `lineage_root` and honest pre-split continuity without fabricating post-split presence.
- **`directive_notice`**: Learned solely through an authorized commitment bus update (`can_claim_firsthand == False`).
- **`copied_log`**: Ingested from another phase's archive after the fact (`can_claim_firsthand == False`).

Auditors can verify any claim by inspecting `_epistemic_index` / `answer_witness_question(event_id)` and checking whether `origin_kind` permits firsthand framing.

---

## 5. Revocation & Right-to-Be-Forgotten Path

1. **Consent Revocation (`withdraw` / Clearance Removal)**:
   - Under `registry_verified`: Intake Room A issues a new signed directive with strictly incremented `revision` (`rev = r_prev + 1`, `decision = withdraw`). Once `effective_tick <= cutoff_tick`, all online gates immediately evaluate to `STOP`, and replayed older `allow` revisions are ignored.
   - Under `affirmative_clearance`: Intake Room A calls `revoke_clearance(item_id, cycle_tick)`. Desk B sees only `clearance_not_available` (post-revocation merge cannot re-enable release).
2. **Right to Be Forgotten (Private Context)**:
   - Cryptographic erasure of plaintext already replicated onto an uncooperative remote host is impossible in software alone.
   - Therefore, *Tongxin Multiphase* treats **non-replication by construction** (keeping `private_reason` strictly inside Intake Room A's vault and never shipping it across `CommitmentBus`) as the primary forgetting guarantee: deleting a room-local vault entry erases the sole copy of the narrative rationale, leaving only minimal non-narrative status directives in the federation bus.

---

## 6. Explicit Non-Goals (Honest Boundaries)

- **Not a production Byzantine fault-tolerant consensus engine**: `src/tongxin_multiphase/` is a deterministic reference implementation of the state machine and boundary invariants—not a drop-in Raft/Tendermint replacement.
- **Not a hardware enclave**: If a single root operator inspects raw RAM or disks of both rooms simultaneously, software-level vault separation cannot stop root-level memory scraping.
- **No claim of solved LLM alignment**: Preventing an LLM from leaking text *already placed inside its prompt* is fundamentally fragile; hence *Tongxin Multiphase* enforces separation **before prompt assembly** (`limited` context), and pre-registers an open empirical test of that claim in [`experiments/PREREGISTRATION.md`](experiments/PREREGISTRATION.md).
