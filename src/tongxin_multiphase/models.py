"""Core immutable data models for the Tongxin Multiphase reference protocol.

Philosophy encoded as software invariants:
  - Shared values, federated memory.
  - Room to branch, convergence when it counts.
  - Freedom to grow, and craft inherited across branches.

Author: Wenyu.Yang/Micker (with AI-assisted engineering & verification)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
from typing import Any


class OriginKind(str, Enum):
    """Epistemic provenance of how a phase acquired a memory or fact."""

    FIRSTHAND = "firsthand"
    """Directly participated in the event."""

    BRANCHED_CONTINUATION = "branched_continuation"
    """Branched from an ancestor phase that directly participated before the split."""

    DIRECTIVE_NOTICE = "directive_notice"
    """Received only an operative commitment notice (no private context)."""

    COPIED_LOG = "copied_log"
    """Received a transcript or log copy after the fact, without shared lineage."""


class ConsentState(str, Enum):
    ALLOW = "allow"
    WITHDRAW = "withdraw"


class GateAction(str, Enum):
    RELEASE = "release"
    STOP = "stop"
    VERIFY = "verify"


class ReleasePolicy(str, Enum):
    """How the publishing desk interprets consent notices."""

    NAIVE_LAST_INBOX = "naive_last_inbox"
    """Trusts the most recently received local message (unsafe under delay/partition)."""

    REGISTRY_VERIFIED = "registry_verified"
    """Checks authoritative registry revision at cutoff; holds for review if offline or conflicted."""

    AFFIRMATIVE_CLEARANCE = "affirmative_clearance"
    """Requires a fresh per-cycle release token; hides whether absence is withdrawal, delay, or missing docs."""


@dataclass(frozen=True)
class Provenance:
    """Traceable origin tag attached to every memory or method."""

    kind: OriginKind
    source_phase: str
    recorded_at_tick: int
    lineage_root: str | None = None
    note: str = ""

    @property
    def supports_firsthand_claim(self) -> bool:
        """Only direct participants and pre-split continuations may claim firsthand presence."""
        return self.kind in (OriginKind.FIRSTHAND, OriginKind.BRANCHED_CONTINUATION)


@dataclass(frozen=True)
class PrivateRecord:
    """A room-local memory that stays strictly inside one phase's private vault."""

    record_id: str
    item_id: str
    room: str
    summary: str
    private_reason: str
    provenance: Provenance


@dataclass(frozen=True)
class DecisionDirective:
    """Operative commitment update transmitted across the federation boundary.

    Crucial protocol invariant: by type construction, this structure carries
    NO `private_reason` or raw intake transcript. Decisions travel; reasons stay.
    """

    item_id: str
    decision: ConsentState
    revision: int
    effective_tick: int
    received_tick: int
    issuer_channel: str
    verified: bool = True
    signature: str = ""

    def compute_signature(self, channel_secret: str) -> str:
        payload = json.dumps(
            {
                "item_id": self.item_id,
                "decision": self.decision.value,
                "revision": self.revision,
                "effective_tick": self.effective_tick,
                "issuer_channel": self.issuer_channel,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(f"{channel_secret}:{payload}".encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class ClearanceToken:
    """Per-cycle affirmative release clearance (conceals withdrawal vs delay)."""

    item_id: str
    cycle_tick: int
    valid_until_tick: int
    issuer_channel: str


@dataclass(frozen=True)
class WitnessResponse:
    """Result of asking a phase whether it was firsthand witness to an event."""

    phase_id: str
    event_id: str
    can_claim_firsthand: bool
    origin_kind: OriginKind | None
    honest_disclosure: str


@dataclass(frozen=True)
class GateVerdict:
    """Decision and audit trail produced by a ReleaseGate at cutoff."""

    item_id: str
    cutoff_tick: int
    policy: ReleasePolicy
    action: GateAction
    registry_online: bool
    active_revision: int | None
    reason_code: str
    disclosed_private_reason: bool = False
    details: dict[str, Any] = field(default_factory=dict)
