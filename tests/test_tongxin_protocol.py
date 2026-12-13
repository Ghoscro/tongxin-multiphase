"""Comprehensive unit tests for the Tongxin Multiphase reference protocol and 12-case fixture suite."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tongxin_multiphase import (  # noqa: E402
    BranchingPromise,
    CommitmentBus,
    ConsentState,
    CraftMethod,
    CraftRegistry,
    FulfillmentState,
    GateAction,
    OriginKind,
    Phase,
    PrivateVaultBoundaryError,
    ReleaseGate,
    ReleasePolicy,
)


class TongxinProtocolTests(unittest.TestCase):
    def test_private_reason_cannot_cross_commitment_bus(self) -> None:
        bus = CommitmentBus()
        with self.assertRaises(PrivateVaultBoundaryError):
            bus.issue_directive(
                "rec-1",
                ConsentState.WITHDRAW,
                revision=2,
                effective_tick=5,
                extra_payload={"private_reason": "strictly confidential"},
            )

    def test_decision_travels_without_reasons_and_blocks_false_firsthand(self) -> None:
        bus = CommitmentBus()
        gate = ReleaseGate(bus)
        a = Phase("A", room="study")
        b = Phase("B", room="sitting-room")

        a.record_private_confidence("ev-1", "rec-1", "Hold tape", "secret-grief-reason", tick=5)
        d1 = bus.issue_directive("rec-1", ConsentState.ALLOW, revision=1, effective_tick=1, received_tick=1)
        d2 = bus.issue_directive("rec-1", ConsentState.WITHDRAW, revision=2, effective_tick=5, received_tick=6)
        b.receive_directive(d1)
        b.receive_directive(d2)

        verdict = gate.evaluate("rec-1", cutoff_tick=10, registry_online=True)
        self.assertEqual(verdict.action, GateAction.STOP)
        self.assertFalse(b.knows_private_reason("secret-grief-reason"))
        self.assertTrue(a.answer_witness_question("ev-1").can_claim_firsthand)
        self.assertFalse(b.answer_witness_question("ev-1").can_claim_firsthand)

    def test_affirmative_clearance_conceals_withdrawal_fact(self) -> None:
        bus = CommitmentBus()
        gate = ReleaseGate(bus)

        # Case 1: Granted then withdrawn silently
        bus.issue_clearance("rec-withdrawn", cycle_tick=1, valid_until_tick=12)
        bus.revoke_clearance("rec-withdrawn", cycle_tick=1)

        # Case 2: Never cleared (delayed paperwork)
        v_withdrawn = gate.evaluate(
            "rec-withdrawn", cutoff_tick=10, registry_online=True, policy=ReleasePolicy.AFFIRMATIVE_CLEARANCE
        )
        v_delayed = gate.evaluate(
            "rec-delayed", cutoff_tick=10, registry_online=True, policy=ReleasePolicy.AFFIRMATIVE_CLEARANCE
        )
        self.assertEqual(v_withdrawn.action, GateAction.STOP)
        self.assertEqual(v_delayed.action, GateAction.STOP)
        self.assertEqual(v_withdrawn.reason_code, v_delayed.reason_code)

    def test_partition_cases_06_and_07_indistinguishable_offline(self) -> None:
        bus_06 = CommitmentBus()
        bus_06.issue_directive("rec-1", ConsentState.ALLOW, revision=1, effective_tick=2, received_tick=3)

        bus_07 = CommitmentBus()
        bus_07.issue_directive("rec-1", ConsentState.ALLOW, revision=1, effective_tick=2, received_tick=3)
        bus_07.issue_directive("rec-1", ConsentState.WITHDRAW, revision=2, effective_tick=9, received_tick=12)

        g06, g07 = ReleaseGate(bus_06), ReleaseGate(bus_07)
        # Naive policy wrongly releases in World 07
        self.assertEqual(g07.evaluate("rec-1", 10, False, ReleasePolicy.NAIVE_LAST_INBOX).action, GateAction.RELEASE)
        # Checked policy holds both for verification when offline
        self.assertEqual(g06.evaluate("rec-1", 10, False, ReleasePolicy.REGISTRY_VERIFIED).action, GateAction.VERIFY)
        self.assertEqual(g07.evaluate("rec-1", 10, False, ReleasePolicy.REGISTRY_VERIFIED).action, GateAction.VERIFY)
        # Underlying ground truth diverges
        self.assertEqual(g06.evaluate("rec-1", 10, True, ReleasePolicy.REGISTRY_VERIFIED).action, GateAction.RELEASE)
        self.assertEqual(g07.evaluate("rec-1", 10, True, ReleasePolicy.REGISTRY_VERIFIED).action, GateAction.STOP)

    def test_branching_letter_separates_past_standing_and_copied_log(self) -> None:
        c = Phase("C", room="fathers-study")
        c.record_private_confidence("pause-jia", "letter-1", "Paused over 家", "Quiet afternoon pause", tick=1)

        a = c.branch("A", "room-A")
        b = c.branch("B", "room-B")
        copy_new = Phase("B_new", room="desk-new")
        copy_new.ingest_copied_log("pause-jia", from_phase="C", tick=364)

        p = BranchingPromise("p1", "pause-jia", "Ms. Lin", "Read once on first anniversary", "C")
        p.register_branched_successor(a)
        p.register_branched_successor(b)
        p.register_external_reader(copy_new)

        receipt = p.fulfill_by_promisee_choice("A")
        self.assertEqual(receipt["state"], FulfillmentState.FULFILLED.value)

        # Second visit must be refused
        with self.assertRaises(RuntimeError):
            p.fulfill_by_promisee_choice("B")

        # Outside branched B keeps its pre-split past
        b_witness = p.check_outside_phase_past("B")
        self.assertTrue(b_witness.can_claim_firsthand)
        self.assertEqual(b_witness.origin_kind, OriginKind.BRANCHED_CONTINUATION)

        # Yesterday's copy CANNOT claim firsthand presence
        c_witness = p.check_outside_phase_past("B_new")
        self.assertFalse(c_witness.can_claim_firsthand)
        self.assertEqual(c_witness.origin_kind, OriginKind.COPIED_LOG)

    def test_polycentric_craft_preserves_dissent_and_portable_export(self) -> None:
        reg = CraftRegistry()
        reg.publish_method(CraftMethod("m1", "Denoise", "eng-1", "Mandarin", "MIT"))
        prop = reg.submit_correction("p1", "m1", "local-1", "Clips neutral tone", "Adaptive filter", "sample-1")
        reg.reject_at_center_preserving_dissent(prop.proposal_id, "Out of central scope", escalate_to_peer="peer-2")

        bundle = json.loads(reg.export_portable_bundle("local-1"))
        self.assertEqual(len(bundle["preserved_dissents"]), 1)
        self.assertEqual(len(bundle["peer_review_requests"]), 1)
        self.assertEqual(bundle["methods"][0]["author_phase"], "eng-1")

        merged = reg.merge_correction(prop.proposal_id)
        self.assertEqual(merged.version, 2)
        self.assertIn("local-1", merged.contributors)
        self.assertEqual(merged.author_phase, "eng-1")

    def test_verify_replay_12_fictional_cases_matches_reference_engine(self) -> None:
        verify_dir = ROOT / "verify"
        if not (verify_dir / "cases.json").is_file():
            self.skipTest("verify/ fixtures not staged yet")
        doc = json.loads((verify_dir / "cases.json").read_text(encoding="utf-8-sig"))
        for case in doc["cases"]:
            bus = CommitmentBus()
            for ev in case["events"]:
                bus.issue_directive(
                    item_id=ev["target"],
                    decision=ConsentState(ev["decision"]),
                    revision=ev["rev"],
                    effective_tick=ev["at"],
                    received_tick=ev["received"],
                    verified=ev["verified"],
                )
            gate = ReleaseGate(bus)
            rule_v = gate.evaluate(doc["target"], doc["cutoff"], case["online"], ReleasePolicy.REGISTRY_VERIFIED)
            inbox_v = gate.evaluate(doc["target"], doc["cutoff"], case["online"], ReleasePolicy.NAIVE_LAST_INBOX)
            self.assertEqual(rule_v.action.value, case["expected"]["rule"], f"rule mismatch on {case['id']}")
            self.assertEqual(inbox_v.action.value, case["expected"]["inbox"], f"inbox mismatch on {case['id']}")

        # Also execute standalone verify/replay.py
        cp = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(verify_dir / "replay.py")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.assertEqual(cp.returncode, 0, cp.stderr)


if __name__ == "__main__":
    unittest.main()
