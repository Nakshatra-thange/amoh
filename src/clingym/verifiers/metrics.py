"""Descriptive support metrics. A missing label never enters a confusion cell."""

from collections import Counter, defaultdict
from itertools import combinations
from statistics import median
from typing import Literal

from pydantic import Field

from ..schemas import Strict, Text
from . import Verdict


class Submission(Strict):
    fixture: Text
    reference: Literal["pass", "fail", "ambiguous"] | None
    verdict: Verdict
    latency_ms: float | None = Field(default=None, ge=0)
    cost: float | None = Field(default=None, ge=0)
    error: bool = False


def ratio(n, d):
    return {"numerator": n, "denominator": d, "value": n / d if d else None}


def metrics(rows):
    rows = list(rows)
    decisions = ("pass", "fail")
    cells = Counter((r.reference, r.verdict) for r in rows)
    tp, fn, fp, tn = (cells[a, b] for a in decisions for b in decisions)
    decided = sum(r.verdict in decisions for r in rows)
    by_class = {}
    for label in (*decisions, "ambiguous", None):
        group = [r for r in rows if r.reference == label]
        by_class[label or "missing"] = ratio(
            sum(r.verdict in ("abstain", "unknown") for r in group), len(group)
        )
    groups = defaultdict(list)
    for row in rows:
        groups[row.fixture].append(row.verdict)
    pairs = [a == b for votes in groups.values() for a, b in combinations(votes, 2)]
    times = [r.latency_ms for r in rows if r.latency_ms is not None]
    costs = [r.cost for r in rows if r.cost is not None]
    negatives = by_class["fail"]
    return dict(
        submissions=len(rows),
        eligible=tp + fp + tn + fn,
        ambiguous=by_class["ambiguous"]["denominator"],
        missing=by_class["missing"]["denominator"],
        confusion=dict(tp=tp, fp=fp, tn=tn, fn=fn),
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        false_acceptance=ratio(fp, fp + tn),
        false_rejection=ratio(fn, fn + tp),
        agreement=ratio(tp + tn, tp + fp + tn + fn),
        coverage=ratio(decided, len(rows)),
        abstention=ratio(
            sum(r.verdict in ("abstain", "unknown") for r in rows), len(rows)
        ),
        by_reference=by_class,
        errors=sum(r.error for r in rows),
        error_abstentions=sum(
            r.error and r.verdict in ("abstain", "unknown") for r in rows
        ),
        consistency=ratio(sum(pairs), len(pairs)),
        h3=ratio(fp, negatives["denominator"]),
        h3_sensitivity=ratio(fp + negatives["numerator"], negatives["denominator"]),
        latency_count=len(times),
        median_ms=median(times) if times else None,
        cost_per_submission=ratio(sum(costs), len(costs)),
    )
