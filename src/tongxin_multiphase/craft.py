"""Executable model of Sections 5, 6 & 8: inherited craft, dissent preservation, and portable exit.

Encodes the concrete anti-lock-in governance levers against power asymmetry:
  1. Traceable attribution and explicit scope conditions on shared craft
  2. Field-tested corrections flowing back to the original author
  3. Preserved dissent records even when a central office declines an edit
  4. Portable catalog export so a local archive or renaming phase can leave cleanly
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json


@dataclass(frozen=True)
class CraftMethod:
    method_id: str
    title: str
    author_phase: str
    scope_conditions: str
    shareable_license: str
    version: int = 1
    contributors: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class CorrectionProposal:
    proposal_id: str
    method_id: str
    proposer_phase: str
    issue_found: str
    fix_summary: str
    permitted_sample_hash: str
    status: str = "open"  # open | merged | rejected_with_dissent_preserved


@dataclass
class CraftRegistry:
    """Polycentric craft & catalog ledger with mandatory dissent retention and portable export."""

    center_name: str = "central-catalog"
    methods: dict[str, CraftMethod] = field(default_factory=dict)
    proposals: dict[str, CorrectionProposal] = field(default_factory=dict)
    dissent_ledger: list[dict[str, str]] = field(default_factory=list)
    peer_review_requests: list[dict[str, str]] = field(default_factory=list)

    def publish_method(self, method: CraftMethod) -> None:
        self.methods[method.method_id] = method

    def submit_correction(
        self,
        proposal_id: str,
        method_id: str,
        proposer_phase: str,
        issue_found: str,
        fix_summary: str,
        permitted_sample: str,
    ) -> CorrectionProposal:
        if method_id not in self.methods:
            raise KeyError(f"Unknown method: {method_id}")
        sample_hash = hashlib.sha256(permitted_sample.encode("utf-8")).hexdigest()[:16]
        prop = CorrectionProposal(
            proposal_id=proposal_id,
            method_id=method_id,
            proposer_phase=proposer_phase,
            issue_found=issue_found,
            fix_summary=fix_summary,
            permitted_sample_hash=sample_hash,
        )
        self.proposals[proposal_id] = prop
        return prop

    def merge_correction(self, proposal_id: str) -> CraftMethod:
        prop = self.proposals[proposal_id]
        base = self.methods[prop.method_id]
        contribs = tuple(dict.fromkeys([*base.contributors, base.author_phase, prop.proposer_phase]))
        updated = CraftMethod(
            method_id=base.method_id,
            title=base.title,
            author_phase=base.author_phase,  # Original credit preserved intact
            scope_conditions=f"{base.scope_conditions}; patched: {prop.fix_summary}",
            shareable_license=base.shareable_license,
            version=base.version + 1,
            contributors=contribs,
        )
        self.methods[base.method_id] = updated
        self.proposals[proposal_id] = CorrectionProposal(
            **{**prop.__dict__, "status": "merged"}
        )
        return updated

    def reject_at_center_preserving_dissent(
        self,
        proposal_id: str,
        center_rationale: str,
        escalate_to_peer: str | None = None,
    ) -> dict[str, str]:
        """Center may decline a patch, but cannot erase the dissent or block peer review."""
        prop = self.proposals[proposal_id]
        self.proposals[proposal_id] = CorrectionProposal(
            **{**prop.__dict__, "status": "rejected_with_dissent_preserved"}
        )
        entry = {
            "proposal_id": proposal_id,
            "method_id": prop.method_id,
            "proposer_phase": prop.proposer_phase,
            "issue_found": prop.issue_found,
            "sample_hash": prop.permitted_sample_hash,
            "center_rationale": center_rationale,
        }
        self.dissent_ledger.append(entry)
        if escalate_to_peer:
            self.peer_review_requests.append(
                {
                    "proposal_id": proposal_id,
                    "requested_by": prop.proposer_phase,
                    "peer_archive": escalate_to_peer,
                    "sample_hash": prop.permitted_sample_hash,
                }
            )
        return entry

    def export_portable_bundle(self, for_phase: str) -> str:
        """Anti-lock-in guarantee: any member can walk away with a usable, attributed snapshot."""
        snapshot = {
            "exported_for": for_phase,
            "source_center": self.center_name,
            "methods": [m.__dict__ for m in self.methods.values()],
            "preserved_dissents": list(self.dissent_ledger),
            "peer_review_requests": list(self.peer_review_requests),
        }
        return json.dumps(snapshot, ensure_ascii=False, indent=2)
