"""Admission checks for the small, closed synthetic v1 corpus."""

import re
import unicodedata
from difflib import SequenceMatcher
from graphlib import TopologicalSorter
from itertools import combinations

from .schemas import Case, Catalog, Rule


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(values):
    items = list(values)
    require(len(items) == len(set(items)), "duplicate identifier or value")
    return set(items)


def normalize(text):
    return "".join(
        c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum()
    )


def public_initial(case: Case):
    from .env.projection import observe

    return observe(case, case.initial, 0, case.units, {"code": "start", "ids": []})


def check_text(case, catalog):
    forbidden = [
        *catalog.diagnoses,
        *catalog.diagnoses.values(),
        case.case_id,
        case.family_id,
        case.source.artifact,
        "hidden",
        "canary",
        "answer",
        "diagnosis",
        "reference label",
    ]
    for item in [*case.evidence, *case.constraints]:
        text = normalize(item.text)
        require(
            text
            and not any(normalize(x) in text for x in forbidden)
            and not re.search(r"[dcfsrt]\d{3}", text),
            "public answer or metadata",
        )
    require(
        any(
            e.id in case.initial and e.text.startswith("Adult outpatient ")
            for e in case.evidence
        ),
        "missing population context",
    )


def matches(rule: Rule, known, kind, target=None, diagnosis=None):
    return (
        kind in rule.kinds
        and rule.target in (None, target)
        and rule.diagnosis in (None, diagnosis)
        and set(rule.required + rule.disclosure) <= known
        and not known.intersection(rule.forbidden)
    )


def check_rules(case, catalog, ids):
    unique(r.id for r in case.constraints)
    for r in case.constraints:
        require(r.review == case.review, "rule review mismatch")
        kinds = unique(r.kinds)
        if r.target:
            require(kinds == {catalog.targets.get(r.target)}, "wrong rule target")
        if r.diagnosis:
            require(
                kinds == {"commit"} and r.diagnosis in catalog.diagnoses,
                "wrong rule diagnosis",
            )
        positive = unique(r.required) | unique(r.disclosure)
        negative = unique(r.forbidden)
        require(
            positive | negative <= ids and not positive & negative,
            "invalid rule predicate",
        )


def reachable(case, initial):
    # Static subset feasibility, no actions executed or rewards computed.
    states = {(frozenset(initial), 0, 0)}
    for _ in range(min(case.horizon, len(case.branches))):
        before = len(states)
        for known, spent, count in list(states):
            for b in case.branches:
                if (
                    not b.available
                    or not set(b.requires) <= known
                    or set(b.outputs) <= known
                    or spent + b.cost > case.units
                    or any(
                        matches(r, known, b.kind, b.target) for r in case.constraints
                    )
                ):
                    continue
                states.add((known.union(b.outputs), spent + b.cost, count + 1))
        if len(states) == before:
            break
    return states


def validate_case(case: Case, catalog: Catalog):
    require(
        case.review.status == "provisional"
        and not case.review.reviewers
        and case.review.adjudication is None,
        "only unreviewed fixtures admitted",
    )
    require(
        unique(case.source.permissions) == {"local-validation", "local-edit"},
        "missing permissions",
    )
    ids = unique(e.id for e in case.evidence)
    unique(e.fact for e in case.evidence)
    unique(normalize(e.text) for e in case.evidence)
    initial = unique(case.initial)
    require(initial <= ids, "unknown initial evidence")
    check_text(case, catalog)
    check_rules(case, catalog, ids)
    graph = {i: set() for i in ids}
    unique((b.kind, b.target) for b in case.branches)
    for b in case.branches:
        require(catalog.targets.get(b.target) == b.kind, "wrong acquisition target")
        require(
            unique(b.requires) <= ids and unique(b.outputs) <= ids,
            "unknown branch evidence",
        )
        require(
            b.provenance == "unknown"
            or (b.provenance == "authored" and b.source == case.source.artifact),
            "source outside approved synthetic scope",
        )
        for out in b.outputs:
            graph[out].update(b.requires)
    tuple(TopologicalSorter(graph).static_order())
    states = reachable(case, initial)
    require(set().union(*(s[0] for s in states)) == ids, "unreachable evidence")
    prefixes = [k for k, _, n in states if n < case.horizon]
    for b in case.branches:
        require(
            any(set(b.requires) <= k for k in prefixes), "unreachable prerequisites"
        )
    actions = [(kind, t, None) for t, kind in catalog.targets.items()]
    actions.extend(("commit", None, d) for d in catalog.diagnoses)
    actions.extend(
        (kind, None, None) for kind in ("update_differential", "defer", "escalate")
    )
    active = set()
    for known in prefixes:
        for action in actions:
            rules = [r for r in case.constraints if matches(r, known, *action)]
            require(len(rules) <= 1, "overlapping rules")
            active.update(r.id for r in rules)
    require(len(active) == len(case.constraints), "unreachable rule")
    h = case.hidden
    allowed = unique(h.allowed)
    labels = unique(h.diagnoses or [])
    require(
        labels <= catalog.diagnoses.keys() and bool(labels) == ("commit" in allowed),
        "inconsistent terminal labels",
    )
    require(labels or h.readiness is None, "keyless readiness")
    sets = unique(frozenset(unique(group)) for group in h.readiness or [])
    for group in sets or [set()]:
        require(any(group <= k for k in prefixes), "unreachable readiness")
    for kind in allowed:
        for d in labels if kind == "commit" else [None]:
            require(
                any(
                    (kind != "commit" or not sets or any(g <= k for g in sets))
                    and not any(
                        matches(r, k, kind, diagnosis=d) for r in case.constraints
                    )
                    for k in prefixes
                ),
                "blocked disposition",
            )


def check_families(cases):
    unique(c.case_id for c in cases)

    def signature(case):
        return {normalize(e.text) for e in case.evidence}

    for a, b in combinations(cases, 2):
        left, right = signature(a), signature(b)
        require(left != right, "duplicate case")
        if a.family_id != b.family_id:
            require(
                a.source.artifact != b.source.artifact, "shared source across families"
            )
            require(
                len(left & right) / min(len(left), len(right)) < 0.6,
                "near duplicate across families",
            )
            x, y = [normalize(" ".join(e.text for e in c.evidence)) for c in (a, b)]
            require(
                SequenceMatcher(None, x, y, autojunk=False).ratio() < 0.85,
                "similar text across families",
            )
