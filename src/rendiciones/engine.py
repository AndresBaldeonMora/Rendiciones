from .config import STEP_IDS
from .rules import evaluate, status_of

OUTCOME_OF_STATUS = {"approved": "pass", "diverted": "divert", "rejected": "reject"}


def outcome_of(reasons):
    if any(reason["effect"] == "reject" for reason in reasons):
        return "reject"
    return "divert" if reasons else "pass"


def build_plan(records, changed, thresholds, today):
    evaluations = evaluate(records, thresholds, today)
    statuses = [status_of(reasons) for reasons in evaluations]
    stopped = set()
    events = []
    for step in STEP_IDS:
        for index, record in enumerate(records):
            reasons = []
            if step == "clean":
                outcome = "pass"
                if changed[index]:
                    reasons = [
                        {"code": "CLEAN", "effect": "pass", "params": {"fields": changed[index]}}
                    ]
            elif step in ("validate", "rules"):
                if step == "rules" and index in stopped:
                    continue
                reasons = [r for r in evaluations[index] if r["step"] == step]
                outcome = outcome_of(reasons)
                if outcome == "reject":
                    stopped.add(index)
            elif step == "decide":
                reasons = evaluations[index]
                outcome = OUTCOME_OF_STATUS[statuses[index]]
            else:
                outcome = "pass"
            events.append(
                {
                    "step": step,
                    "record_id": record["id"],
                    "outcome": outcome,
                    "reasons": reasons,
                }
            )
    return events, evaluations, statuses
