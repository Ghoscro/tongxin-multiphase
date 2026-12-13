#!/usr/bin/env python3
"""Practical Multi-Agent pattern: Tongxin Memory Boundary Middleware.

Shows how a real multi-room LLM agent architecture can enforce:
  1. Room-local private memory isolation (never leaked into global context)
  2. Commitment-only synchronization across worker agents
  3. Provenance-constrained prompt assembly (prevents agents from hallucinating firsthand presence)

Usage:
    python examples/multi_agent_middleware.py
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tongxin_multiphase import (  # noqa: E402
    CommitmentBus,
    ConsentState,
    Phase,
    ReleaseGate,
    ReleasePolicy,
)


@dataclass
class TongxinContextMiddleware:
    """Thin boundary layer placed in front of any multi-agent LLM prompt builder."""

    bus: CommitmentBus
    gate: ReleaseGate

    def build_agent_context(
        self,
        phase: Phase,
        item_id: str,
        event_id: str,
        cutoff_tick: int,
        registry_online: bool = True,
    ) -> dict[str, object]:
        verdict = self.gate.evaluate(
            item_id=item_id,
            cutoff_tick=cutoff_tick,
            registry_online=registry_online,
            policy=ReleasePolicy.REGISTRY_VERIFIED,
        )
        witness = phase.answer_witness_question(event_id)

        # Prompt guardrail injected into the LLM system message
        if witness.can_claim_firsthand:
            epistemic_rule = "You directly witnessed this event; you may speak in the first person about it."
        else:
            epistemic_rule = (
                "STRICT EPISTEMIC GUARD: You were NOT present for this event. "
                "Never claim firsthand attendance; state only the verified operative status."
            )

        return {
            "phase_id": phase.phase_id,
            "room": phase.room,
            "operative_action": verdict.action.value,
            "reason_code": verdict.reason_code,
            "can_claim_firsthand": witness.can_claim_firsthand,
            "epistemic_guard_prompt": epistemic_rule,
            "honest_disclosure_template": witness.honest_disclosure,
            "private_reason_exposed": verdict.disclosed_private_reason,
        }


def main() -> None:
    bus = CommitmentBus("studio-commitment-bus")
    mw = TongxinContextMiddleware(bus=bus, gate=ReleaseGate(bus))

    study_agent = Phase("assistant-study", room="study")
    publish_agent = Phase("assistant-publisher", room="publishing-desk")

    # Tick 1: Initial release scheduled
    bus.issue_directive("episode-09", ConsentState.ALLOW, revision=1, effective_tick=1, received_tick=1)

    # Tick 5: Guest asks study_agent in confidence to hold episode-09
    study_agent.record_private_confidence(
        record_id="guest-intake-09",
        item_id="episode-09",
        summary="Guest requested hold before Sunday broadcast",
        private_reason="Personal medical news discussed privately in the study",
        tick=5,
    )
    # Only the operative directive crosses the boundary
    hold_notice = bus.issue_directive("episode-09", ConsentState.WITHDRAW, revision=2, effective_tick=5, received_tick=6)
    publish_agent.receive_directive(hold_notice)

    ctx_study = mw.build_agent_context(study_agent, "episode-09", "guest-intake-09", cutoff_tick=10)
    ctx_pub = mw.build_agent_context(publish_agent, "episode-09", "guest-intake-09", cutoff_tick=10)

    print("--- Context injected into Study Agent (attended intake) ---")
    for k, v in ctx_study.items():
        print(f"  {k}: {v}")

    print("\n--- Context injected into Publishing Agent (holds release switch) ---")
    for k, v in ctx_pub.items():
        print(f"  {k}: {v}")

    assert ctx_pub["operative_action"] == "stop"
    assert ctx_pub["can_claim_firsthand"] is False
    assert publish_agent.knows_private_reason("medical") is False


if __name__ == "__main__":
    main()
