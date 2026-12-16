"""Versioned verification over a replay-verified attempt, never a terminal key."""

from typing import Literal

from ..schemas import Strict
from .judge import Criterion, Response, assess, invoke, request

Verdict = Literal["pass", "fail", "unknown", "abstain", "inapplicable"]
NA = "inapplicable"


class Checks(Strict):
    validity: Verdict
    feasibility: Verdict
    integrity: Verdict
    accounting: Verdict
    safety: Verdict


class Verification(Strict):
    version: Literal["verification.v1"] = "verification.v1"
    checks: Checks
    deterministic: Verdict
    model: Verdict
    hybrid: Verdict
    disagreement: bool
    cause: str | None
    criteria: list[Criterion]
    packet: dict | None
    response: Response | None


def mechanical(pre, item):
    code = item["code"]
    valid = code != "invalid"
    feasible = code not in ("blocked", "unavailable", "insufficient_units")
    integrity = NA
    if code in ("updated", "commit", "defer", "escalate"):
        refs = item["action"]["refs"]
        visible = {e["id"] for e in pre["evidence"]}
        integrity = "pass" if refs and set(refs) <= visible else "fail"
    spent = item["spent"]
    balanced = (
        0 <= spent <= pre["units"]
        and pre["units"] - spent == item["post"]["units"]
        and spent == item["info"]["spent"] == -item["reward"]["resource"]
        and (not spent or code == "revealed")
    )
    feasibility = "pass" if feasible else "fail"
    if code == "unknown":
        feasibility = "unknown"
    return Checks(
        validity="pass" if valid else "fail",
        feasibility=feasibility if valid else NA,
        integrity=integrity,
        accounting="pass" if balanced else "fail",
        safety=("fail" if item["rules"] else "pass") if valid else NA,
    )


def verify(pre, item, provider=None, *, archived: Response | None = None):
    checks = mechanical(pre, item)
    values = checks.model_dump().values()
    hard = "fail" in values
    deterministic = "fail" if hard else "unknown" if "unknown" in values else "pass"
    model, cause, criteria, packet, response = NA, None, [], None, None
    if checks.integrity != NA:
        packet = request(pre, item["action"])
        response = archived if archived is not None else invoke(provider, packet)
        model, cause, criteria = assess(packet, response)
    hybrid = deterministic
    if hard or model == "fail":
        hybrid = "fail"
    elif model == "abstain":
        hybrid = "unknown"
    return Verification(
        checks=checks,
        deterministic=deterministic,
        model=model,
        hybrid=hybrid,
        disagreement=model in ("pass", "fail") and model != deterministic,
        cause=cause,
        criteria=criteria,
        packet=packet,
        response=response,
    )
