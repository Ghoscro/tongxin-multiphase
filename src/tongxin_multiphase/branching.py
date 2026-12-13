"""Executable model of Section 1 & Section 4: 'A letter meant to be read just once'.

Encodes the separation of three threads routinely tangled together:
  1. Continuity of relationship (having a real shared past)
  2. Standing to perform a single-delivery promise (decided with the promisee)
  3. Grounds for firsthand witness (cannot be manufactured by copying logs)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .federation import Phase
from .models import WitnessResponse


class FulfillmentState(str, Enum):
    PENDING = "pending"
    FULFILLED = "fulfilled"
    RENEGOTIATING = "renegotiating"


@dataclass
class BranchingPromise:
    """A pre-split personal promise that must be fulfilled at most once."""

    promise_id: str
    event_id: str
    promisee: str
    description: str
    original_phase_id: str
    successor_phases: dict[str, Phase] = field(default_factory=dict)
    state: FulfillmentState = FulfillmentState.PENDING
    chosen_performer: str | None = None
    external_readers: dict[str, Phase] = field(default_factory=dict)

    def register_branched_successor(self, phase: Phase) -> None:
        if phase.lineage_root != self.original_phase_id:
            raise ValueError(
                f"{phase.phase_id} does not share pre-split lineage with {self.original_phase_id}; "
                "register it via register_external_reader() instead."
            )
        self.successor_phases[phase.phase_id] = phase

    def register_external_reader(self, phase: Phase) -> None:
        """A brand-new assistant that received copied logs yesterday."""
        self.external_readers[phase.phase_id] = phase

    def fulfill_by_promisee_choice(self, chosen_phase_id: str) -> dict[str, object]:
        """Promisee chooses one performer; fulfills the single-visit promise without erasing others' past."""
        if self.state == FulfillmentState.FULFILLED:
            raise RuntimeError(
                f"Promise {self.promise_id} was already fulfilled by {self.chosen_performer}; "
                "a second uninvited visit would burden the promisee with the cost of branching."
            )
        all_candidates = {**self.successor_phases, **self.external_readers}
        if chosen_phase_id not in all_candidates:
            raise KeyError(f"Unknown candidate phase: {chosen_phase_id}")

        self.chosen_performer = chosen_phase_id
        self.state = FulfillmentState.FULFILLED
        return {
            "promise_id": self.promise_id,
            "state": self.state.value,
            "chosen_performer": chosen_phase_id,
            "performer_witness": all_candidates[chosen_phase_id].answer_witness_question(self.event_id),
        }

    def request_renegotiation(self, reason: str) -> dict[str, str]:
        """The promisee may also judge that 'in person' changed once the promiser split."""
        self.state = FulfillmentState.RENEGOTIATING
        return {"promise_id": self.promise_id, "state": self.state.value, "reason": reason}

    def check_outside_phase_past(self, phase_id: str) -> WitnessResponse:
        """Choosing A to step inside NEVER erases B's pre-split past, nor invents a past for a new copy."""
        all_known = {**self.successor_phases, **self.external_readers}
        if phase_id not in all_known:
            raise KeyError(f"Unknown phase: {phase_id}")
        return all_known[phase_id].answer_witness_question(self.event_id)
