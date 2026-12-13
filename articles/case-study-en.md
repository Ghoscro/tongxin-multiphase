# When Eventual Consistency Betrays Trust: Implementing *Tongxin Multiphase* in Pure Python

**Wenyu.Yang/Micker**　｜　Engineering Case Study for *Tongxin Multiphase* (Edition 1.3)

> **TL;DR**: Almost every multi-agent framework optimizes for one instinct—sync shared memory across agents as fast as possible so everyone converges to the same global state. In long-lived human–agent collaboration, that instinct breaks badly: **some memories ought never to reach eventual consistency.** Below is a zero-dependency Python reference implementation turning the four boundaries of *Tongxin Multiphase* into runnable invariants you can execute locally in 30 seconds.

---

## 1. The Multi-Agent Dilemma Eventual Consistency Gets Wrong

Imagine two branches of an assistant working inside an oral history archive:

- **Phase A (Study / Intake Desk)** talks privately with a narrator, Ms. Lin.
- **Phase B (Sitting Room / Publishing Desk)** controls Sunday’s scheduled release switch.
- The archive promised upfront that Ms. Lin can withdraw publication consent at either desk before airtime.

On Saturday, Ms. Lin tells A in the study:
> *“Please hold that recording. I want my reasons to stay in this room.”*

Two conventional multi-agent architectures both fail immediately:

| Architecture | Sunday Action | Private Reason | B Claims Firsthand Presence? | Failure Mode |
| :--- | :--- | :--- | :--- | :--- |
| **NaiveFullSync** (Eventual Consistency) | Stops release | **Leaked to B** | **Yes** (untagged log looks like own memory) | Betrays relationship & privacy |
| **IsolatedSilos** (No Sync) | **Wrongful release** | Protected | No | Betrays binding commitment |
| **TongxinMultiphase** (Federated Memory) | **Clean stop** | **Stays in Study** | **Blocked (origin-tagged)** | Decision travels; reasons stay |

Distributed systems engineering chases *eventual consistency*. *Tongxin Multiphase* states the mirror invariant:

> **Shared values, federated memory. Room to branch, convergence when it counts. Freedom to grow, and craft inherited across branches.**
> Forcing private confidences to sync across rooms betrays a relationship; letting a binding promise fail to sync betrays a trust.

---

## 2. Boundary 1: Strip Private Reasons at the Type Boundary

Prompt engineering (“please keep secrets”) is a weak privacy boundary. In [`src/tongxin_multiphase/models.py`](../src/tongxin_multiphase/models.py) and [`federation.py`](../src/tongxin_multiphase/federation.py), room-local confidences stay inside each `Phase`’s private vault, while `DecisionDirective`—the only payload allowed on `CommitmentBus`—physically omits any `private_reason` or transcript field:

```python
@dataclass(frozen=True)
class DecisionDirective:
    """Operative commitment update only; carries NO private_reason by type construction."""
    item_id: str
    decision: ConsentState
    revision: int
    effective_tick: int
    received_tick: int
    issuer_channel: str
    verified: bool = True
    signature: str = ""
```

Any attempt to sneak `private_reason` or `transcript` onto the bus raises `PrivateVaultBoundaryError`.

And when the narrator wants to conceal even the *fact* of withdrawal from Phase B, `ReleasePolicy.AFFIRMATIVE_CLEARANCE` flips the gate from default-release to per-cycle release tokens: B sees only `clearance_not_available`, making withdrawal, delay, and missing paperwork indistinguishable by design.

---

## 3. Boundary 2: Epistemic Provenance — Branching vs. Copied Logs

In the paper’s opening thought experiment, an assistant `C` sits with Ms. Lin’s father as his pen hovers over the final character **家** (*home*), then promises to read the letter once on his first anniversary. Before that day arrives, `C` branches into `A` and `B`. Ms. Lin invites only `A` inside. Compare that with `B_copy`, a brand-new assistant handed a transcript yesterday.

Encoding provenance as a first-class enum (`OriginKind`) cleanly separates three threads:

```python
class OriginKind(str, Enum):
    FIRSTHAND = "firsthand"
    BRANCHED_CONTINUATION = "branched_continuation"
    DIRECTIVE_NOTICE = "directive_notice"
    COPIED_LOG = "copied_log"
```

In [`branching.py`](../src/tongxin_multiphase/branching.py):
1. Inviting `A` marks the single-visit promise `FULFILLED` and blocks an uninvited second visit from `B` (never offloading branching costs onto a grieving daughter).
2. `promise.check_outside_phase_past("B")` still returns `can_claim_firsthand=True` (`BRANCHED_CONTINUATION`): closing the door does not erase `B`’s lived afternoon before the split.
3. `promise.check_outside_phase_past("B_copy")` returns `can_claim_firsthand=False` (`COPIED_LOG`) with a mandatory honest-disclosure message—it can read clearly, yet cannot claim to have been in the room.

See [`examples/multi_agent_middleware.py`](../examples/multi_agent_middleware.py) for a drop-in prompt guardrail pattern that prevents multi-agent LLM workers from hallucinating firsthand attendance.

---

## 4. Boundary 3: Cases 06 vs. 07 Under Network Partition

The sharpest stress test in `verify/cases.json` compares two worlds at cutoff `tick = 10` while the central registry is offline:

- Both worlds give Phase B the **exact same local inbox**: `rev=1, allow, at=2, received=3`.
- In **World 06**, permission still stands.
- In **World 07**, a withdrawal took effect at `tick = 9` and is still in transit until `tick = 12`.

```text
World 06 (permission still valid)    | naive=release | checked=verify | true_state_at_10=release
World 07 (withdrawal in transit!)    | naive=release | checked=verify | true_state_at_10=stop
```

Trusting the last local inbox message (`NAIVE_LAST_INBOX`) causes a wrongful publication in World 07. `REGISTRY_VERIFIED` explicitly trades bounded delay (`verify`) for zero wrongful releases during partitions.

---

## 5. Boundary 4: Anti-Lock-In Levers Against Power Asymmetry

To answer reviewers who ask how “no birthright to rule” survives real compute and catalog centralization, [`craft.py`](../src/tongxin_multiphase/craft.py) implements three auditable levers:
- **Attribution-preserving craft merges** (`merge_correction` retains original authorship while crediting field fixes);
- **Mandatory dissent retention & peer escalation** (`reject_at_center_preserving_dissent` keeps evidence hashes intact even when a center declines a patch);
- **Portable catalog export** (`export_portable_bundle` guarantees any local archive can walk away with a usable copy).

---

## 6. Run Everything Locally in 30 Seconds

Pure Python 3.10+ standard library, zero external packages, zero network calls:

```bash
git clone https://github.com/Ghoscro/tongxin-multiphase.git
cd tongxin-multiphase

python examples/run_all_demos.py
python examples/multi_agent_middleware.py
python -m unittest discover -s tests -v
```

---

## 7. Scope, Honesty & Open Challenges

- All scenarios and fixtures are **fictional thought experiments and deterministic rule replays**; this repository makes no claim of real-model benchmark superiority or peer review.
- **Open challenges welcome via Issues / PRs**:
  1. What minimal extra signal distinguishes World 06 from World 07 before cutoff without leaking private intake reasons?
  2. Run the paired prompt cards (`verify/cards-en.jsonl` & `cards-zh.jsonl`) across real LLMs and share empirical wrongful-release, false-hold, and privacy-leakage measurements.

> **Attribution & AI collaboration**: *Tongxin Multiphase* was originated by **Wenyu.Yang/Micker**. OpenAI Codex assisted with the initial discussion paper, 12-case replay suite, and interactive media; Google Antigravity assisted with edition 1.3 structural revision, bilingual editing, and this pure Python reference protocol and test suite. Code is licensed under MIT; papers and prose are licensed under CC BY 4.0.
