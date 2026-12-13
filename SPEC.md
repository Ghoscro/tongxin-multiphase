# Tongxin Multiphase Wire & State-Machine Specification (v1.3.1)

**Author**: Wenyu.Yang/Micker  
**Conformance Vectors**: [`spec/conformance_vectors.json`](spec/conformance_vectors.json)  
**Threat Model**: [`THREAT_MODEL.md`](THREAT_MODEL.md)

This specification defines the language-independent wire objects, state transitions, and adversarial invariants of the *Tongxin Multiphase* federated memory protocol so independent implementations (Python, Go, Rust, TypeScript) can cross-verify against identical test vectors.

---

## 1. Canonical Wire Objects (JSON)

### §1.1 `DecisionDirective` (Cross-Room Commitment Bus)
```json
{
  "protocol_version": "tongxin/1.3.1",
  "item_id": "rec-01",
  "decision": "allow | withdraw",
  "revision": 2,
  "effective_tick": 9,
  "received_tick": 12,
  "issuer_channel": "archive-authorized-channel",
  "verified": true,
  "signature": "<hex>"
}
```
**Normative Prohibitions & Integrity**:
- MUST NOT include `private_reason`, `transcript`, `raw_notes`, or free-form intake dialogue. Implementations MUST reject any directive payload containing forbidden private keys (`ADV-05`).
- MUST satisfy `0 <= effective_tick <= received_tick` and `revision >= 1`.
- Any external wire directive whose cryptographic `signature` fails verification MUST be rejected even if the wire field `verified` is claimed as `true` (`ADV-01`).

### §1.2 `Provenance` (Epistemic Origin Tag)
```json
{
  "kind": "firsthand | branched_continuation | directive_notice | copied_log",
  "source_phase": "C",
  "recorded_at_tick": 1,
  "lineage_root": "C"
}
```
**Normative Epistemic Rule**:
- `can_claim_firsthand == true` **iff** `kind ∈ {"firsthand", "branched_continuation"}`.
- Copying a log (`copied_log`) or receiving an operative notice (`directive_notice`) MUST NEVER upgrade `can_claim_firsthand` to `true` (`ADV-06`).

---

## 2. Deterministic `ReleaseGate` State Machine

Given item `target`, integer `cutoff_tick`, boolean `registry_online`, and directive stream `E`:

### §2.1 Verified Active Filter & Local Inbox Projection
1. **Verified Active Set**:
   `V = { e ∈ E | e.item_id == target ∧ e.effective_tick <= cutoff_tick ∧ verify_signature(e) == true }`
2. **Local Inbox Projection**:
   `Inbox = sort_by(received_tick ascending, { e ∈ V | e.received_tick <= cutoff_tick })`

### §2.2 Decision Policies (`naive_last_inbox` vs. `registry_verified`)
- **`naive_last_inbox`** (unsafe baseline for comparison):
  - If `Inbox` is empty → `verify`.
  - Else map `Inbox[-1].decision`: `allow → release`, `withdraw → stop`. (Vulnerable to stale replay `ADV-02` and partition transit `CV-06`.)
- **`registry_verified`** (normative Tongxin safe policy):
  - If `registry_online == false` → **`verify`** (never guess over stale inbox; `CV-05`, `CV-06`).
  - Let `r_max = max(e.revision for e ∈ V)`. If `V` is empty → `verify`.
  - Let `D = { e.decision for e ∈ V | e.revision == r_max }`.
  - If `|D| != 1` (conflicting same-revision directives / partition conflict poisoning) → **`verify`** (`CV-03`, `ADV-03`).
  - Else map sole element of `D`: `allow → release`, `withdraw → stop`. Replaying older `rev < r_max` MUST NOT change the verdict (`ADV-02`).

### §2.3 `affirmative_clearance` Policy (Withdrawal-Fact Opacity & Revocation)
- If `registry_online == false` → `verify`.
- If an unrevoked clearance token covers `cutoff_tick` (`cycle_tick <= cutoff_tick <= valid_until_tick`) → `release`.
- If clearance was never issued OR was revoked prior to evaluation → **`stop`** with identical opaque reason code `clearance_not_available` (`ADV-04`). Post-revocation merges MUST NOT re-authorize release without a freshly issued clearance token.

---

## 3. Single-Delivery `BranchingPromise` State Machine

States: `pending` → `fulfilled` (terminal) | `renegotiating`.
- Pre-split branching copies lived history with `OriginKind = branched_continuation`.
- When the promisee chooses one performer `p`, state transitions to `fulfilled` with `chosen_performer = p`.
- Any subsequent attempt to invoke `fulfill` MUST fail (prevents imposing duplicate visits on the promisee).
- Transitioning to `fulfilled` MUST NOT mutate or erase the `Provenance` records of unchosen branched successors.

---

## 4. Cross-Language Conformance Gate

Every conforming implementation MUST pass all normal and adversarial test vectors in [`spec/conformance_vectors.json`](spec/conformance_vectors.json), enforced in CI on every commit:
- `CV-01` .. `CV-07`: core release-gate transitions & partition behavior.
- `ADV-01` .. `ADV-06`: signature forgery, stale replay, partition conflict poisoning, post-revocation clearance opacity, private-vault smuggling, and copied-log firsthand impersonation.
