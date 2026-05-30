# The Three Laws of the Decision Vault

These three laws are the governing doctrine of the ORPI Decision Vault. They
predate the Operational Decision Standard: ODS Core's principles of immutability,
counterfactual reasoning, and temporal integrity were distilled from them. They
are reproduced here as the doctrinal core of this reference implementation,
lightly edited for a general audience.

---

## Law I — Counterfactual Intelligence

**No decision without a shadow.**

Every material decision must record at least one viable counterfactual. The
record must preserve:

- the chosen action,
- the strongest rejected alternative,
- the expected risks,
- the expected rewards,
- the confidence behind the choice.

Judgment can only be evaluated against the path not taken. A decision recorded
without its alternatives cannot be learned from later, because there is nothing
to compare it to.

## Law II — Irreversible Memory

**Memory is written once and never rewritten.**

Once a decision is recorded in the vault, it cannot be edited, overwritten,
cleaned up, or retroactively improved. If understanding changes, a new record is
appended — the original is never replaced. Reality is not overwritten with a
later explanation of it.

## Law III — Temporal Integrity

**Reality is timestamped. Understanding evolves. Memory preserves both.**

Mutation of historical decisions is prohibited. Corrections are appended.
Reflections are appended. Revised models are appended. But the past itself
remains untouched. A system that can rewrite its own history cannot be held to
account by it.

---

## How the laws map to ODS and to this code

| Law | ODS principle | Enforced by |
|-----|---------------|-------------|
| I — Counterfactual Intelligence | Counterfactuals | `decision_record.build_decision` requires a shadow; `write_gate` refuses a shadowless record |
| II — Irreversible Memory | Immutability | `write_gate.write_decision` writes once and never overwrites; `verify_integrity` detects any later alteration |
| III — Temporal Integrity | Temporal Integrity | `write_gate` enforces strictly monotonic timestamps and a hash chain; `verify_integrity` re-checks both |

The standard these laws became is published at
[github.com/ODS-Foundation/ods-specification](https://github.com/ODS-Foundation/ods-specification).
