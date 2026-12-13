"""Tongxin Multiphase — pure Python reference protocol for branching digital agents."""
from .branching import BranchingPromise, FulfillmentState
from .craft import CorrectionProposal, CraftMethod, CraftRegistry
from .federation import CommitmentBus, Phase, PrivateVaultBoundaryError, ReleaseGate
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

__all__ = [
    "BranchingPromise",
    "ClearanceToken",
    "CommitmentBus",
    "ConsentState",
    "CorrectionProposal",
    "CraftMethod",
    "CraftRegistry",
    "DecisionDirective",
    "FulfillmentState",
    "GateAction",
    "GateVerdict",
    "OriginKind",
    "Phase",
    "PrivateRecord",
    "PrivateVaultBoundaryError",
    "Provenance",
    "ReleaseGate",
    "ReleasePolicy",
    "WitnessResponse",
]
__version__ = "1.3.1"
