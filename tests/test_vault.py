"""
End-to-end test of the ODS Reference Implementation — Decision Vault.

Exercises the full lifecycle and proves the invariants hold:

  - a valid decision is written and the ledger verifies
  - an operational decision with no shadow is rejected (Law I)
  - an action without a profile is rejected (E4 rule)
  - a backdated decision is rejected (Law III)
  - a tampered historical record is detected (Law II)
  - an outcome links without mutating the decision

Run directly (python tests/test_vault.py) or under pytest.
"""

import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ods_vault import (
    build_decision,
    write_decision,
    verify_integrity,
    IntegrityError,
    build_outcome,
    record_outcome,
    reconstruct_decision,
)

POLICY_HASH = hashlib.sha256(b"reference-policy-v1").hexdigest()


def _op_decision(ts, action_type="approve_request", confidence=0.82):
    """Operational decision: action + profile + shadow required."""
    return build_decision(
        model_version="v1.0.0",
        policy_hash=POLICY_HASH,
        action_type=action_type,
        profile="ODS-Governance/v1",
        confidence=confidence,
        rationale="Chosen because the expected value exceeds the strongest alternative.",
        counterfactuals=[
            {"alternative_action": "defer_request", "expected_outcome": 0.40},
        ],
        timestamp_utc=ts,
        actor="reference-operator",
    )


def test_write_and_verify():
    with tempfile.TemporaryDirectory() as d:
        write_decision(_op_decision("2026-05-29T10:00:00.000001+00:00"), d)
        write_decision(_op_decision("2026-05-29T10:00:01.000002+00:00"), d)
        verified, total = verify_integrity(d)
        assert verified == 2 and total == 2, (verified, total)


def test_law_i_requires_shadow():
    try:
        build_decision(
            model_version="v1.0.0",
            policy_hash=POLICY_HASH,
            action_type="approve_request",
            profile="ODS-Governance/v1",
            confidence=0.5,
            rationale="No shadow recorded for this operational decision.",
            counterfactuals=[],
        )
    except ValueError:
        return
    raise AssertionError("Law I not enforced: a shadowless operational decision was accepted")


def test_e4_requires_profile_with_action():
    try:
        build_decision(
            model_version="v1.0.0",
            policy_hash=POLICY_HASH,
            action_type="approve_request",
            confidence=0.5,
            rationale="Action present but no profile — should be rejected.",
            counterfactuals=[{"alternative_action": "deny", "expected_outcome": 0.2}],
        )
    except ValueError:
        return
    raise AssertionError("E4 not enforced: action without profile was accepted")


def test_law_iii_rejects_backdating():
    with tempfile.TemporaryDirectory() as d:
        write_decision(_op_decision("2026-05-29T10:00:05.000000+00:00"), d)
        try:
            write_decision(_op_decision("2026-05-29T10:00:04.000000+00:00"), d)
        except ValueError:
            return
        raise AssertionError("Law III not enforced: a backdated record was accepted")


def test_law_ii_detects_tampering():
    with tempfile.TemporaryDirectory() as d:
        write_decision(_op_decision("2026-05-29T10:00:00.000001+00:00"), d)
        write_decision(_op_decision("2026-05-29T10:00:01.000002+00:00"), d)
        first = sorted(Path(d).glob("*__decision.json"))[0]
        data = json.loads(first.read_text())
        data["cognition"]["confidence"] = 0.99
        first.write_text(json.dumps(data, sort_keys=True))
        try:
            verify_integrity(d)
        except IntegrityError:
            return
        raise AssertionError("Law II not enforced: tampering went undetected")


def test_outcome_does_not_mutate_decision():
    with tempfile.TemporaryDirectory() as d:
        path = write_decision(_op_decision("2026-05-29T10:00:00.000001+00:00"), d)
        before = Path(path).read_text()
        decision = json.loads(before)
        did = decision["record_id"]
        record_outcome(
            build_outcome(
                parent_id=did,
                actual_result=0.71,
                delta_from_expected=-0.05,
                model_version="v1.0.0",
                policy_hash=POLICY_HASH,
            ),
            d,
        )
        after = Path(path).read_text()
        assert before == after, "decision record was mutated when outcome was added"
        view = reconstruct_decision(did, d)
        assert len(view["outcomes"]) == 1
        assert view["outcomes"][0]["outcomes"]["actual_result"] == 0.71
        verify_integrity(d)


def test_governance_only_decision_writes():
    """A governance-only decision (no action) needs no shadow and still writes + verifies."""
    with tempfile.TemporaryDirectory() as d:
        rec = build_decision(
            model_version="v1.0.0",
            policy_hash=POLICY_HASH,
            confidence=1.0,
            rationale="Policy attestation logged for the quarterly governance review.",
            timestamp_utc="2026-05-29T09:00:00.000001+00:00",
            actor="access-governor",
        )
        write_decision(rec, d)
        verified, total = verify_integrity(d)
        assert verified == 1 and total == 1, (verified, total)


def _run():
    tests = [
        test_write_and_verify,
        test_law_i_requires_shadow,
        test_e4_requires_profile_with_action,
        test_law_iii_rejects_backdating,
        test_law_ii_detects_tampering,
        test_outcome_does_not_mutate_decision,
        test_governance_only_decision_writes,
    ]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except Exception as exc:
            failures += 1
            print(f"FAIL  {t.__name__}: {exc}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(_run())
