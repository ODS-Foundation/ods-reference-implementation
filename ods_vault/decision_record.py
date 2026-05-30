"""
Decision records for the ODS Reference Implementation.

Builds DECISION records that conform to ODS Core v2.0.0. The ODS v2 envelope
places record_id, record_type, and timestamp_utc at the top level; identity
carries only model_version and policy_hash.

Two modes:
  - Governance-only (no action_type): no action section, no profile required.
  - Operational (action_type given): action section included, profile required
    (E4 rule), and at least one counterfactual required (Decision Vault Law I).

Canonical hash and ledger chaining are managed here and by the write gate.
"""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from jsonschema import validate as _js_validate
from jsonschema import ValidationError  # re-exported for callers

SCHEMA_VERSION = "2.0.0"

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema" / "ods_record_v2.json"

AUDIT_EVENTS = {"DECISION_CREATED", "VERIFIED", "AUDITED"}


def _load_schema() -> Dict[str, Any]:
    with open(_SCHEMA_PATH, "r", encoding="utf-8") as handle:
        return json.load(handle)


def now_utc() -> str:
    """ISO-8601 UTC timestamp with microsecond precision."""
    return datetime.now(timezone.utc).isoformat()


def build_decision(
    *,
    model_version: str,
    policy_hash: str,
    confidence: float,
    rationale: str,
    counterfactuals: Optional[List[Dict[str, Any]]] = None,
    decision_id: Optional[str] = None,
    timestamp_utc: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
    action_type: Optional[str] = None,
    action_extra: Optional[Dict[str, Any]] = None,
    cognition_extra: Optional[Dict[str, Any]] = None,
    profile: Optional[str] = None,
    actor: str = "system",
) -> Dict[str, Any]:
    """Build an ODS v2.0.0-conformant DECISION record.

    When action_type is given (operational decision):
      - profile is required (E4 rule).
      - at least one counterfactual is required (Decision Vault Law I).
    When action_type is absent (governance-only decision):
      - profile and counterfactuals are optional.
    """
    if action_type is not None:
        if profile is None:
            raise ValueError(
                "E4: profile is required when an action section is present"
            )
        if not counterfactuals:
            raise ValueError(
                "Law I: at least one counterfactual is required for an operational decision"
            )
    for cf in (counterfactuals or []):
        if "alternative_action" not in cf or "expected_outcome" not in cf:
            raise ValueError(
                "each counterfactual needs alternative_action and expected_outcome"
            )

    decision_id = decision_id or str(uuid.uuid4())
    timestamp_utc = timestamp_utc or now_utc()

    cognition: Dict[str, Any] = {"confidence": confidence, "rationale": rationale}
    if cognition_extra:
        cognition.update(cognition_extra)

    record: Dict[str, Any] = {
        "_schema_version": SCHEMA_VERSION,
        "record_type": "DECISION",
        "record_id": decision_id,
        "timestamp_utc": timestamp_utc,
        "identity": {
            "model_version": model_version,
            "policy_hash": policy_hash,
        },
        "cognition": cognition,
        "governance": {
            "audit_trail": [
                {
                    "timestamp_utc": timestamp_utc,
                    "event": "DECISION_CREATED",
                    "actor": actor,
                }
            ]
        },
    }

    if profile is not None:
        record["profile"] = profile
    if context:
        record["context"] = context
    if action_type is not None:
        action: Dict[str, Any] = {"action_type": action_type}
        if action_extra:
            action.update(action_extra)
        record["action"] = action
    if counterfactuals:
        record["counterfactuals"] = list(counterfactuals)

    return record


def canonical_hash(record: Dict[str, Any]) -> str:
    """Deterministic SHA-256 over the record, excluding the record_hash field.

    ledger_prev_hash, when present, is part of the hashed payload, so the hash
    binds each record to its predecessor in the ledger.
    """
    payload = {k: v for k, v in record.items() if k != "record_hash"}
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def validate(record: Dict[str, Any]) -> None:
    """Validate a record against the ODS v2.0.0 core schema.

    Raises jsonschema.ValidationError if the record is not conformant. Integrity
    fields (record_hash, ledger_prev_hash) are permitted as additional properties.
    """
    _js_validate(instance=record, schema=_load_schema())


__all__ = [
    "SCHEMA_VERSION",
    "AUDIT_EVENTS",
    "build_decision",
    "canonical_hash",
    "validate",
    "now_utc",
    "ValidationError",
]
