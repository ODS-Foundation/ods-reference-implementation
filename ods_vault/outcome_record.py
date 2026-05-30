"""
Outcome records for the ODS Reference Implementation.

ODS v2 records outcomes as separate OUTCOME records linked to their parent
DECISION by parent_id. The DECISION record is never modified; the audit view
joins decision to outcomes at read time.
"""

import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from .decision_record import now_utc, SCHEMA_VERSION

DEFAULT_OUTCOMES_FILE = "outcomes.jsonl"


def build_outcome(
    *,
    parent_id: str,
    actual_result: float,
    delta_from_expected: float,
    model_version: str,
    policy_hash: str,
    outcome_id: Optional[str] = None,
    timestamp_utc: Optional[str] = None,
    realized_at: Optional[str] = None,
    outcome_status: str = "FINAL",
    outcome_quality: Optional[float] = None,
    actor: str = "system",
) -> Dict[str, Any]:
    """Build an ODS v2.0.0-conformant OUTCOME record linked to a DECISION."""
    if not parent_id:
        raise ValueError("parent_id is required to link an outcome to a decision")
    if outcome_status not in ("PARTIAL", "FINAL"):
        raise ValueError(f"invalid outcome_status: {outcome_status} (allowed: PARTIAL, FINAL)")

    ts = timestamp_utc or now_utc()
    outcomes: Dict[str, Any] = {
        "actual_result": actual_result,
        "realized_at": realized_at or ts,
        "delta_from_expected": delta_from_expected,
    }
    if outcome_quality is not None:
        outcomes["outcome_quality"] = outcome_quality

    return {
        "_schema_version": SCHEMA_VERSION,
        "record_type": "OUTCOME",
        "record_id": outcome_id or str(uuid.uuid4()),
        "timestamp_utc": ts,
        "parent_id": parent_id,
        "outcome_status": outcome_status,
        "outcomes": outcomes,
        "governance": {
            "audit_trail": [
                {
                    "timestamp_utc": ts,
                    "event": "OUTCOME_LOGGED",
                    "actor": actor,
                }
            ]
        },
    }


def record_outcome(outcome: Dict[str, Any], vault_dir: str | os.PathLike) -> str:
    """Append an outcome record to the outcomes ledger. Returns the file path."""
    vault = Path(vault_dir)
    vault.mkdir(parents=True, exist_ok=True)
    path = vault / DEFAULT_OUTCOMES_FILE
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(outcome, sort_keys=True, ensure_ascii=False))
        handle.write("\n")
    return str(path)


def load_outcomes(vault_dir: str | os.PathLike) -> list:
    path = Path(vault_dir) / DEFAULT_OUTCOMES_FILE
    if not path.exists():
        return []
    outcomes = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                outcomes.append(json.loads(line))
    return outcomes


__all__ = ["build_outcome", "record_outcome", "load_outcomes"]
