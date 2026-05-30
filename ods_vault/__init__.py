"""
ODS Reference Implementation — Decision Vault.

A faithful implementation of the Operational Decision Standard (ODS) Core
v2.0.0, published at github.com/ODS-Foundation/ods-specification.

The vault records decisions so that they cannot be quietly rewritten, so that
every operational decision carries the alternative it was weighed against, and
so that the whole history can be verified by anyone.

Public API:

    build_decision(...)        -> a schema-valid ODS v2.0.0 DECISION record
    write_decision(record, d)  -> validate, chain, and append it (the gate)
    verify_integrity(d)        -> prove the whole ledger is intact
    build_outcome(...)         -> an OUTCOME record linked to a DECISION
    record_outcome(o, d)       -> append it (DECISION stays immutable)
    reconstruct_decision(id,d) -> the full audit view for one decision
"""

from .decision_record import build_decision, canonical_hash, validate, now_utc
from .write_gate import write_decision, load_ledger
from .verify_integrity import verify_integrity, IntegrityError
from .outcome_record import build_outcome, record_outcome, load_outcomes
from .audit import reconstruct_decision

__version__ = "2.0.0"

__all__ = [
    "build_decision",
    "canonical_hash",
    "validate",
    "now_utc",
    "write_decision",
    "load_ledger",
    "verify_integrity",
    "IntegrityError",
    "build_outcome",
    "record_outcome",
    "load_outcomes",
    "reconstruct_decision",
]
