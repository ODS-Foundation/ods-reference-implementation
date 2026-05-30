"""
Integrity verification for the ORPI Decision Vault.

Walks the ledger in order and proves four things about it:

  1. Schema      - every record still conforms to ODS v2.0.0.
  2. Temporal    - timestamps never move backward (Law III).
  3. Tamper      - each record's recomputed hash matches its stored hash, so
                   no historical record has been altered (Law II).
  4. Chain       - each record's ledger_prev_hash matches the previous record's
                   hash, so no record has been inserted, removed, or reordered.

Any failure raises IntegrityError naming the offending record.
"""

from pathlib import Path
from typing import Tuple

from .decision_record import canonical_hash, validate
from .write_gate import load_ledger, _parse_timestamp


class IntegrityError(Exception):
    """Raised when the ledger fails verification."""


def verify_integrity(vault_dir: str) -> Tuple[int, int]:
    """Verify the whole ledger. Returns (verified_count, total_count).

    Raises IntegrityError on the first violation found.
    """
    records = load_ledger(Path(vault_dir))

    last_ts = None
    last_hash = None
    verified = 0

    for record in records:
        record_id = record.get("record_id", "<unknown>")

        # 1. Schema
        try:
            validate(record)
        except Exception as exc:
            raise IntegrityError(f"{record_id}: schema violation: {exc}") from exc

        # 2. Temporal order
        ts = _parse_timestamp(record["timestamp_utc"])
        if last_ts is not None and ts <= last_ts:
            raise IntegrityError(f"{record_id}: timestamp order violation")
        last_ts = ts

        # 3. Tamper check
        stored = record.get("record_hash")
        if not isinstance(stored, str) or not stored.startswith("sha256:"):
            raise IntegrityError(f"{record_id}: record_hash missing or malformed")
        recomputed = canonical_hash(record)
        if recomputed != stored:
            raise IntegrityError(f"{record_id}: record_hash mismatch (record altered)")

        # 4. Chain continuity
        prev = record.get("ledger_prev_hash")
        if prev != last_hash:
            raise IntegrityError(
                f"{record_id}: broken chain "
                f"(ledger_prev_hash does not match previous record)"
            )
        last_hash = stored
        verified += 1

    return verified, len(records)


__all__ = ["verify_integrity", "IntegrityError"]
