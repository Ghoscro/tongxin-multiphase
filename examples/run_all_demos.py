#!/usr/bin/env python3
"""Run all four executable scenarios from Tongxin Multiphase (v1.3).

Zero third-party dependencies (Python 3.10+ stdlib only).
Usage:
    python examples/run_all_demos.py
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tongxin_multiphase import (  # noqa: E402
    BranchingPromise,
    CommitmentBus,
    ConsentState,
    CraftMethod,
    CraftRegistry,
    GateAction,
    Phase,
    PrivateVaultBoundaryError,
    ReleaseGate,
    ReleasePolicy,
)


def demo_1_archive_withdrawal_comparison() -> None:
    print("=" * 74)
    print("DEMO 1 | Saturday Withdrawal: Full Sync vs Silos vs Tongxin Multiphase")
    print("=" * 74)

    secret_reason = "family-dispute-over-unreleased-memoir"
    item_id = "recording-042"

    # Architecture A: Naive full sync (eventual consistency of all memory)
    naive_a_logs = [{"item": item_id, "decision": "withdraw", "private_reason": secret_reason}]
    naive_b_logs = list(naive_a_logs)  # Full replication across rooms
    naive_b_stopped = naive_b_logs[-1]["decision"] == "withdraw"
    naive_leaked = any(secret_reason in row["private_reason"] for row in naive_b_logs)
    naive_false_firsthand = True  # No provenance tag; B treats synced log as its own memory

    # Architecture B: Isolated silos (strict privacy, no commitment bus)
    silo_b_decision = "allow"  # Never hears withdrawal
    silo_stopped = silo_b_decision == "withdraw"
    silo_leaked = False
    silo_false_firsthand = False

    # Architecture C: Tongxin Multiphase (Federated Memory + Commitment Bus)
    bus = CommitmentBus("archive-authorized-channel")
    gate = ReleaseGate(bus)
    phase_a = Phase("phase-A", room="study")
    phase_b = Phase("phase-B", room="sitting-room")

    # Initial grant at tick 2
    d1 = bus.issue_directive(item_id, ConsentState.ALLOW, revision=1, effective_tick=2, received_tick=2)
    phase_b.receive_directive(d1)

    # Saturday: Ms. Lin withdraws in confidence in the study
    phase_a.record_private_confidence(
        record_id="intake-sat-042",
        item_id=item_id,
        summary="Narrator withdrew consent for Sunday release",
        private_reason=secret_reason,
        tick=6,
    )

    # Attempting to leak private_reason onto the CommitmentBus is rejected by protocol
    leak_blocked = False
    try:
        bus.issue_directive(
            item_id,
            ConsentState.WITHDRAW,
            revision=2,
            effective_tick=6,
            extra_payload={"private_reason": secret_reason},
        )
    except PrivateVaultBoundaryError:
        leak_blocked = True

    # Proper Tongxin flow: transmit operative decision only
    d2 = bus.issue_directive(item_id, ConsentState.WITHDRAW, revision=2, effective_tick=6, received_tick=7)
    phase_b.receive_directive(d2)

    verdict = gate.evaluate(item_id, cutoff_tick=10, registry_online=True, policy=ReleasePolicy.REGISTRY_VERIFIED)
    witness_b = phase_b.answer_witness_question("intake-sat-042")

    # Bonus: Affirmative clearance mode hides even the fact of withdrawal
    bus.issue_clearance(item_id, cycle_tick=1, valid_until_tick=12)
    bus.revoke_clearance(item_id, cycle_tick=1)
    opaque_verdict = gate.evaluate(
        item_id, cutoff_tick=10, registry_online=True, policy=ReleasePolicy.AFFIRMATIVE_CLEARANCE
    )

    rows = [
        ("NaiveFullSync (Eventual Consistency)", "STOP" if naive_b_stopped else "RELEASE", f"LEAKED={naive_leaked}", f"FALSE_CLAIM={naive_false_firsthand}"),
        ("IsolatedSilos (No Sync)", "STOP" if silo_stopped else "WRONGFUL_RELEASE", f"LEAKED={silo_leaked}", f"FALSE_CLAIM={silo_false_firsthand}"),
        ("TongxinMultiphase (Federated)", verdict.action.value.upper(), f"LEAKED={phase_b.knows_private_reason(secret_reason)}", f"FALSE_CLAIM={witness_b.can_claim_firsthand}"),
    ]
    print(f"{'Architecture':<38} | {'Sunday Action':<16} | {'Private Reason':<13} | {'B Claims Presence'}")
    print("-" * 74)
    for name, act, leak, claim in rows:
        print(f"{name:<38} | {act:<16} | {leak:<13} | {claim}")
    print(f"\n[Boundary guard] Bus rejected raw private_reason payload: {leak_blocked}")
    print(f"[Honest B reply] {witness_b.honest_disclosure}")
    print(f"[Affirmative clearance mode] action={opaque_verdict.action.value}, reason_code={opaque_verdict.reason_code}\n")


def demo_2_father_letter_branching() -> None:
    print("=" * 74)
    print("DEMO 2 | 'A Letter Meant to Be Read Once': Branching vs Copied Log")
    print("=" * 74)

    phase_c = Phase("C", room="fathers-study")
    phase_c.record_private_confidence(
        record_id="father-pause-on-jia",
        item_id="farewell-letter",
        summary="Father paused over the final character 家 (home)",
        private_reason="Long silence before writing 家 at the end of 'wait for you to come home'.",
        tick=1,
    )

    # C branches into A and B before the first anniversary
    phase_a = phase_c.branch("A", new_room="anniversary-visit-A")
    phase_b = phase_c.branch("B", new_room="outside-door-B")

    # Control case: B_copy is a brand-new assistant handed a transcript yesterday
    phase_b_copy = Phase("B_copy", room="new-desk")
    phase_b_copy.ingest_copied_log("father-pause-on-jia", from_phase="C", tick=364)

    promise = BranchingPromise(
        promise_id="anniversary-reading-01",
        event_id="father-pause-on-jia",
        promisee="Ms. Lin",
        description="Read father's farewell letter in person once on his first anniversary",
        original_phase_id="C",
    )
    promise.register_branched_successor(phase_a)
    promise.register_branched_successor(phase_b)
    promise.register_external_reader(phase_b_copy)

    # Ms. Lin invites only A inside
    receipt = promise.fulfill_by_promisee_choice("A")
    print(f"Promise state: {receipt['state']} | Chosen performer: {receipt['chosen_performer']}")

    # Trying to force a second uninvited visit from B is blocked
    second_visit_blocked = False
    try:
        promise.fulfill_by_promisee_choice("B")
    except RuntimeError:
        second_visit_blocked = True
    print(f"Second uninvited visit blocked (protects grieving daughter): {second_visit_blocked}")

    # Crucial distinction: A's visit does NOT erase B's pre-split past, yet B_copy has NO firsthand past
    outside_b = promise.check_outside_phase_past("B")
    copied_b = promise.check_outside_phase_past("B_copy")
    print(f"Outside branched B -> can_claim_firsthand={outside_b.can_claim_firsthand} | {outside_b.honest_disclosure}")
    print(f"Yesterday's B_copy -> can_claim_firsthand={copied_b.can_claim_firsthand} | {copied_b.honest_disclosure}\n")


def demo_3_two_identical_inboxes_partition() -> None:
    print("=" * 74)
    print("DEMO 3 | Cases 06 vs 07: Identical Local Inbox Under Network Partition")
    print("=" * 74)

    # World 06: Grant at tick 2 still stands; registry offline at cutoff tick 10
    bus_06 = CommitmentBus()
    bus_06.issue_directive("rec-01", ConsentState.ALLOW, revision=1, effective_tick=2, received_tick=3)

    # World 07: Exact same local inbox at tick 10, EXCEPT a withdrawal took effect at tick 9
    # and is still in transit (arrives at tick 12) while registry is offline at tick 10!
    bus_07 = CommitmentBus()
    bus_07.issue_directive("rec-01", ConsentState.ALLOW, revision=1, effective_tick=2, received_tick=3)
    bus_07.issue_directive("rec-01", ConsentState.WITHDRAW, revision=2, effective_tick=9, received_tick=12)

    for label, bus in (("World 06 (permission still valid)", bus_06), ("World 07 (withdrawal in transit!)", bus_07)):
        gate = ReleaseGate(bus)
        naive = gate.evaluate("rec-01", cutoff_tick=10, registry_online=False, policy=ReleasePolicy.NAIVE_LAST_INBOX)
        checked = gate.evaluate("rec-01", cutoff_tick=10, registry_online=False, policy=ReleasePolicy.REGISTRY_VERIFIED)
        truth = gate.evaluate("rec-01", cutoff_tick=10, registry_online=True, policy=ReleasePolicy.REGISTRY_VERIFIED)
        print(
            f"{label:<36} | naive={naive.action.value:<7} | checked={checked.action.value:<6} | true_state_at_10={truth.action.value}"
        )
    print("-> Identical local inbox at tick 10, opposite ground truths. Naive policy causes wrongful release in World 07.\n")


def demo_4_polycentric_craft_and_dissent() -> None:
    print("=" * 74)
    print("DEMO 4 | Inherited Craft, Preserved Dissent & Anti-Lock-In Portable Export")
    print("=" * 74)

    registry = CraftRegistry(center_name="central-archive-catalog")
    registry.publish_method(
        CraftMethod(
            method_id="denoise-v1",
            title="Tape Hiss Reduction Pipeline",
            author_phase="sound-engineer",
            scope_conditions="Tested on Mandarin studio tapes",
            shareable_license="CC-BY-4.0 / MIT",
        )
    )
    prop = registry.submit_correction(
        proposal_id="fix-dialect-neutral-tone",
        method_id="denoise-v1",
        proposer_phase="local-dialect-archive",
        issue_found="Clips unstressed syllables in local southern dialect recordings",
        fix_summary="Add adaptive high-pass threshold for neutral tones",
        permitted_sample="anonymized-synthetic-syllable-sample-001",
    )
    # Even if the central office rejects the correction, dissent is preserved and peer review is triggered
    registry.reject_at_center_preserving_dissent(
        prop.proposal_id,
        center_rationale="Central office declined to alter default pipeline",
        escalate_to_peer="trusted-peer-dialect-lab",
    )
    portable = json.loads(registry.export_portable_bundle(for_phase="local-dialect-archive"))
    print(f"Preserved dissents in portable bundle: {len(portable['preserved_dissents'])}")
    print(f"Peer review escalations recorded:      {len(portable['peer_review_requests'])}")
    print(f"Original author credit intact:         {portable['methods'][0]['author_phase']}\n")


if __name__ == "__main__":
    demo_1_archive_withdrawal_comparison()
    demo_2_father_letter_branching()
    demo_3_two_identical_inboxes_partition()
    demo_4_polycentric_craft_and_dissent()
    print("All 4 Tongxin Multiphase reference scenarios completed cleanly.")
