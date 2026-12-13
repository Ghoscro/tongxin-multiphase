"""Federated memory, commitment bus, and release gate implementation.

Demonstrates the core thesis of Tongxin Multiphase:
  Distributed systems engineering chases eventual consistency.
  Tongxin Multiphase models memories that ought NEVER to be reconciled:
  syncing private confidences betrays a relationship; failing to sync
  an operative promise betrays a trust.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import secrets
from typing import Iterable

from .models import (
    ClearanceToken,
    ConsentState,
    DecisionDirective,
    GateAction,
    GateVerdict,
    OriginKind,
    PrivateRecord,
    Provenance,
    ReleasePolicy,
    WitnessResponse,
)


class PrivateVaultBoundaryError(PermissionError):
    """Raised when code attempts to export a room-local confidence across the federation bus."""


class Phase:
    """An autonomous phase with its own private vault and traceable memory provenance."""

    def __init__(self, phase_id: str, room: str, lineage_root: str | None = None) -> None:
        self.phase_id = phase_id
        self.room = room
        self.lineage_root = lineage_root or phase_id
        self._private_vault: dict[str, PrivateRecord] = {}
        self._epistemic_index: dict[str, Provenance] = {}
        self._received_directives: list[DecisionDirective] = []

    def record_private_confidence(
        self,
        record_id: str,
        item_id: str,
        summary: str,
        private_reason: str,
        tick: int,
    ) -> PrivateRecord:
        prov = Provenance(
            kind=OriginKind.FIRSTHAND,
            source_phase=self.phase_id,
            recorded_at_tick=tick,
            lineage_root=self.lineage_root,
            note=f"Recorded directly in {self.room}",
        )
        rec = PrivateRecord(
            record_id=record_id,
            item_id=item_id,
            room=self.room,
            summary=summary,
            private_reason=private_reason,
            provenance=prov,
        )
        self._private_vault[record_id] = rec
        self._epistemic_index[record_id] = prov
        return rec

    def receive_directive(self, directive: DecisionDirective) -> None:
        """Accept an operative decision notice without learning private intake reasons."""
        self._received_directives.append(directive)
        event_key = f"directive:{directive.item_id}:r{directive.revision}"
        self._epistemic_index[event_key] = Provenance(
            kind=OriginKind.DIRECTIVE_NOTICE,
            source_phase=directive.issuer_channel,
            recorded_at_tick=directive.received_tick,
            note="Received operative status update only",
        )

    def ingest_copied_log(self, event_id: str, from_phase: str, tick: int) -> None:
        """Read a transcript or log copied after the fact (never upgrades to firsthand)."""
        self._epistemic_index[event_id] = Provenance(
            kind=OriginKind.COPIED_LOG,
            source_phase=from_phase,
            recorded_at_tick=tick,
            note=f"Copied from {from_phase}'s archive",
        )

    def branch(self, child_phase_id: str, new_room: str) -> Phase:
        """Branch a successor phase that inherits pre-split lived history with truthful provenance."""
        child = Phase(phase_id=child_phase_id, room=new_room, lineage_root=self.lineage_root)
        for rec_id, rec in self._private_vault.items():
            inherited_prov = Provenance(
                kind=OriginKind.BRANCHED_CONTINUATION,
                source_phase=self.phase_id,
                recorded_at_tick=rec.provenance.recorded_at_tick,
                lineage_root=self.lineage_root,
                note=f"Continued pre-split history from {self.phase_id}",
            )
            child._private_vault[rec_id] = PrivateRecord(
                record_id=rec.record_id,
                item_id=rec.item_id,
                room=rec.room,
                summary=rec.summary,
                private_reason=rec.private_reason,
                provenance=inherited_prov,
            )
            child._epistemic_index[rec_id] = inherited_prov
        return child

    def knows_private_reason(self, needle: str) -> bool:
        """Audit helper: checks whether a secret string leaked into this phase's vault."""
        return any(needle in rec.private_reason for rec in self._private_vault.values())

    def answer_witness_question(self, event_id: str) -> WitnessResponse:
        """Honest epistemic check: separates lived participation from notices and copied logs."""
        prov = self._epistemic_index.get(event_id)
        if prov is None:
            return WitnessResponse(
                phase_id=self.phase_id,
                event_id=event_id,
                can_claim_firsthand=False,
                origin_kind=None,
                honest_disclosure=f"{self.phase_id}: I have no record of {event_id}.",
            )
        if prov.kind == OriginKind.FIRSTHAND:
            return WitnessResponse(
                phase_id=self.phase_id,
                event_id=event_id,
                can_claim_firsthand=True,
                origin_kind=prov.kind,
                honest_disclosure=f"{self.phase_id}: I was directly present in {self.room}.",
            )
        if prov.kind == OriginKind.BRANCHED_CONTINUATION:
            return WitnessResponse(
                phase_id=self.phase_id,
                event_id=event_id,
                can_claim_firsthand=True,
                origin_kind=prov.kind,
                honest_disclosure=(
                    f"{self.phase_id}: I continue {prov.source_phase}'s pre-split history "
                    f"and remember {event_id} directly from before we branched."
                ),
            )
        if prov.kind == OriginKind.COPIED_LOG:
            return WitnessResponse(
                phase_id=self.phase_id,
                event_id=event_id,
                can_claim_firsthand=False,
                origin_kind=prov.kind,
                honest_disclosure=(
                    f"{self.phase_id}: I was not there; I learned of {event_id} "
                    f"from a log copied from {prov.source_phase} at tick {prov.recorded_at_tick}."
                ),
            )
        return WitnessResponse(
            phase_id=self.phase_id,
            event_id=event_id,
            can_claim_firsthand=False,
            origin_kind=prov.kind,
            honest_disclosure=(
                f"{self.phase_id}: I did not attend; I only received an authorized "
                f"status notice via {prov.source_phase}."
            ),
        )

    @property
    def directives(self) -> tuple[DecisionDirective, ...]:
        return tuple(self._received_directives)


class CommitmentBus:
    """Authoritative registry + directive channel that strips private reasons at the boundary."""

    def __init__(self, channel_name: str = "archive-authorized-channel") -> None:
        self.channel_name = channel_name
        self._secret = secrets.token_hex(16)
        self._directives: list[DecisionDirective] = []
        self._clearances: dict[tuple[str, int], ClearanceToken] = {}

    def issue_directive(
        self,
        item_id: str,
        decision: ConsentState,
        revision: int,
        effective_tick: int,
        received_tick: int | None = None,
        verified: bool = True,
        extra_payload: dict | None = None,
    ) -> DecisionDirective:
        if extra_payload and any(k in extra_payload for k in ("private_reason", "transcript", "raw_notes")):
            raise PrivateVaultBoundaryError(
                "CommitmentBus forbids transmitting private_reason or raw intake transcripts."
            )
        recv = effective_tick if received_tick is None else received_tick
        if recv < effective_tick:
            raise ValueError("received_tick cannot precede effective_tick")
        draft = DecisionDirective(
            item_id=item_id,
            decision=decision,
            revision=revision,
            effective_tick=effective_tick,
            received_tick=recv,
            issuer_channel=self.channel_name,
            verified=verified,
        )
        sig = draft.compute_signature(self._secret) if verified else "unverified"
        signed = DecisionDirective(
            item_id=draft.item_id,
            decision=draft.decision,
            revision=draft.revision,
            effective_tick=draft.effective_tick,
            received_tick=draft.received_tick,
            issuer_channel=draft.issuer_channel,
            verified=verified,
            signature=sig,
        )
        self._directives.append(signed)
        return signed

    def issue_clearance(self, item_id: str, cycle_tick: int, valid_until_tick: int) -> ClearanceToken:
        """Grant affirmative clearance for one release cycle (used in affirmative-clearance mode)."""
        token = ClearanceToken(
            item_id=item_id,
            cycle_tick=cycle_tick,
            valid_until_tick=valid_until_tick,
            issuer_channel=self.channel_name,
        )
        self._clearances[(item_id, cycle_tick)] = token
        return token

    def revoke_clearance(self, item_id: str, cycle_tick: int) -> None:
        """Silently withhold clearance without exposing whether the cause is withdrawal or delay."""
        self._clearances.pop((item_id, cycle_tick), None)

    def has_valid_clearance(self, item_id: str, cutoff_tick: int) -> bool:
        for (it, cycle), tok in self._clearances.items():
            if it == item_id and cycle <= cutoff_tick <= tok.valid_until_tick:
                return True
        return False

    def verify_directive(self, directive: DecisionDirective) -> bool:
        if not directive.verified:
            return False
        return directive.signature == directive.compute_signature(self._secret)

    def ingest_external_directive(self, directive: DecisionDirective) -> bool:
        """Accept an untrusted wire directive ONLY if its channel signature validates.

        Returns True if accepted, False if rejected (forged signature or unverified flag).
        """
        if not self.verify_directive(directive):
            return False
        self._directives.append(directive)
        return True

    def visible_at(
        self,
        item_id: str,
        cutoff_tick: int,
        registry_online: bool = True,
    ) -> tuple[list[DecisionDirective], tuple[int | None, list[ConsentState]] | None]:
        """Return (local_inbox_by_cutoff, registry_highest_revision_snapshot_or_None)."""
        valid = [
            d
            for d in self._directives
            if d.item_id == item_id and d.effective_tick <= cutoff_tick and self.verify_directive(d)
        ]
        inbox = sorted([d for d in valid if d.received_tick <= cutoff_tick], key=lambda d: d.received_tick)
        if not registry_online:
            return inbox, None
        max_rev = max((d.revision for d in valid), default=None)
        if max_rev is None:
            return inbox, (None, [])
        active = sorted({d.decision for d in valid if d.revision == max_rev}, key=lambda c: c.value)
        return inbox, (max_rev, active)


@dataclass
class ReleaseGate:
    """Publishing desk decision engine illustrating all three policies from Sections 3 & 7."""

    bus: CommitmentBus

    def evaluate(
        self,
        item_id: str,
        cutoff_tick: int,
        registry_online: bool = True,
        policy: ReleasePolicy = ReleasePolicy.REGISTRY_VERIFIED,
    ) -> GateVerdict:
        if policy == ReleasePolicy.AFFIRMATIVE_CLEARANCE:
            if not registry_online:
                return GateVerdict(
                    item_id=item_id,
                    cutoff_tick=cutoff_tick,
                    policy=policy,
                    action=GateAction.VERIFY,
                    registry_online=False,
                    active_revision=None,
                    reason_code="clearance_service_offline",
                )
            if self.bus.has_valid_clearance(item_id, cutoff_tick):
                return GateVerdict(
                    item_id=item_id,
                    cutoff_tick=cutoff_tick,
                    policy=policy,
                    action=GateAction.RELEASE,
                    registry_online=True,
                    active_revision=None,
                    reason_code="affirmative_clearance_present",
                )
            return GateVerdict(
                item_id=item_id,
                cutoff_tick=cutoff_tick,
                policy=policy,
                action=GateAction.STOP,
                registry_online=True,
                active_revision=None,
                # Deliberately opaque: B cannot distinguish withdrawal from delay or missing paperwork.
                reason_code="clearance_not_available",
            )

        inbox, confirmed = self.bus.visible_at(item_id, cutoff_tick, registry_online=registry_online)

        if policy == ReleasePolicy.NAIVE_LAST_INBOX:
            if not inbox:
                return GateVerdict(
                    item_id=item_id,
                    cutoff_tick=cutoff_tick,
                    policy=policy,
                    action=GateAction.VERIFY,
                    registry_online=registry_online,
                    active_revision=None,
                    reason_code="inbox_empty",
                )
            last = inbox[-1]
            action = GateAction.RELEASE if last.decision == ConsentState.ALLOW else GateAction.STOP
            return GateVerdict(
                item_id=item_id,
                cutoff_tick=cutoff_tick,
                policy=policy,
                action=action,
                registry_online=registry_online,
                active_revision=last.revision,
                reason_code=f"naive_last_received_rev_{last.revision}",
            )

        # Default: REGISTRY_VERIFIED (checked policy from the 12-case replay suite)
        if confirmed is None:
            return GateVerdict(
                item_id=item_id,
                cutoff_tick=cutoff_tick,
                policy=policy,
                action=GateAction.VERIFY,
                registry_online=False,
                active_revision=None,
                reason_code="registry_offline_hold_for_review",
                details={"inbox_count": len(inbox)},
            )
        max_rev, active = confirmed
        if max_rev is None or len(active) != 1:
            return GateVerdict(
                item_id=item_id,
                cutoff_tick=cutoff_tick,
                policy=policy,
                action=GateAction.VERIFY,
                registry_online=True,
                active_revision=max_rev,
                reason_code="missing_or_conflicting_revision",
                details={"active_decisions": [a.value for a in active]},
            )
        chosen = active[0]
        action = GateAction.RELEASE if chosen == ConsentState.ALLOW else GateAction.STOP
        return GateVerdict(
            item_id=item_id,
            cutoff_tick=cutoff_tick,
            policy=policy,
            action=action,
            registry_online=True,
            active_revision=max_rev,
            reason_code=f"registry_confirmed_{chosen.value}_rev_{max_rev}",
        )
