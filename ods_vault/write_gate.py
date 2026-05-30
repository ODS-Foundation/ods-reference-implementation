"""
The write gate for the ORPI Decision Vault.

This is where the three laws of the Decision Vault are enforced in code:

  Law I  (Counterfactual Intelligence) - the record schema requires a shadow.
  Law II (Irreversible Memory)         - records are written once, never edited.
  Law III(Temporal Integrity)          - timestamps are strictly monotonic and
                                          each record is hash-chained to the last.

A decision that does not pass the gate is never written. A decision that passes
is written to its own file, whose name encodes its timestamp, and can never be
overwritten.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .decision_record import canonical_hash, validate

DECISION_SUFFIX = "__decision.json"


def _parse_timestamp(timestamp_utc: str) -> datetime:
    if not timestamp_utc:
        raise ValueError("timestamp_utc is required")
    try:
        return datetime.fromisoformat(
            timestamp_utc.replace("Z", "+00:00")
        ).astimezone(timezone.utc)
    except ValueError as exc:
        raise ValueError("timestamp_utc must be ISO-8601") from exc


def _filename_for(timestamp_utc: str) -> str:
    stamp = _parse_timestamp(timestamp_utc).strftime("%Y%m%dT%H%M%S%f")
    return f"{stamp}Z{DECISION_SUFFIX}"


def _decision_files(vault_dir: Path) -> List[Path]:
    if not vault_dir.exists():
        return []
    return sorted(p for p in vault_dir.iterdir() if p.name.endswith(DECISION_SUFFIX))


def load_ledger(vault_dir: Path) -> List[Dict[str, Any]]:
    """Return all decision records in ledger (filename/timestamp) order."""
    records: List[Dict[str, Any]] = []
    for path in _decision_files(vault_dir):
        with open(path, "r", encoding="utf-8") as handle:
            records.append(json.load(handle))
    return records


def _latest(vault_dir: Path) -> Optional[Dict[str, Any]]:
    records = load_ledger(vault_dir)
    return records[-1] if records else None


def write_decision(record: Dict[str, Any], vault_dir: str | os.PathLike) -> str:
    """Validate, chain, and append a decision record. Returns the written path.

    Raises on any violation; nothing is written unless every law passes.
    """
    vault = Path(vault_dir)

    # Schema conformance
    validate(record)
    # Law I (scoped to operational decisions): a decision that carries an action
    # must record at least one counterfactual. Governance-only records are exempt,
    # matching build_decision.
    if record.get("action") is not None and not record.get("counterfactuals"):
        raise ValueError("Law I: an operational decision must record at least one counterfactual")

    timestamp_utc = record["timestamp_utc"]
    last = _latest(vault)

    # Law III: time only moves forward
    if last is not None:
        last_ts = _parse_timestamp(last["timestamp_utc"])
        if _parse_timestamp(timestamp_utc) <= last_ts:
            raise ValueError("Law III: non-monotonic or duplicate timestamp")

    # Hash chain: bind this record to its predecessor, then seal it
    chained = dict(record)
    chained["ledger_prev_hash"] = last["record_hash"] if last else None
    chained["record_hash"] = canonical_hash(chained)

    # Law II: write once
    vault.mkdir(parents=True, exist_ok=True)
    path = vault / _filename_for(timestamp_utc)
    if path.exists():
        raise FileExistsError("Law II: record already exists and cannot be overwritten")

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(chained, sort_keys=True, ensure_ascii=False))
        handle.write("\n")

    return str(path)


__all__ = ["write_decision", "load_ledger", "DECISION_SUFFIX"]
