"""
Audit reconstruction for the ORPI Decision Vault.

Given a decision_id, reassemble the full account of a decision from the
append-only ledger: the decision itself, the shadows it was weighed against,
its governance trail, and every outcome that was later linked to it.

This is the read side of the vault. It never mutates anything.
"""

from pathlib import Path
from typing import Any, Dict

from .write_gate import load_ledger
from .outcome_record import load_outcomes


def reconstruct_decision(decision_id: str, vault_dir: str) -> Dict[str, Any]:
    """Return a complete audit view for a single decision.

    Raises KeyError if the decision is not in the ledger.
    """
    if not decision_id:
        raise ValueError("decision_id is required")

    decisions = load_ledger(Path(vault_dir))
    match = next(
        (r for r in decisions if r.get("record_id") == decision_id),
        None,
    )
    if match is None:
        raise KeyError(f"decision not found: {decision_id}")

    linked_outcomes = [
        o for o in load_outcomes(vault_dir) if o.get("parent_id") == decision_id
    ]

    return {
        "decision": match,
        "counterfactuals": match.get("counterfactuals", []),
        "audit_trail": match.get("governance", {}).get("audit_trail", []),
        "outcomes": linked_outcomes,
        "record_hash": match.get("record_hash"),
    }


__all__ = ["reconstruct_decision"]
