"""Offline vector finalization. Only this scorer reads the private rubric."""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from ..schemas import EvidenceID, Strict
from ..validation import require, unique

Weight = Annotated[int | float, Field(ge=0, le=1_000_000)]


class Weights(Strict):
    terminal: Weight
    acquisition: Weight
    justification: Weight
    uncertainty: Weight
    resource: Weight


class Config(Strict):
    version: Literal["rewards.v1"]
    weights: Weights
    relevance: dict[str, list[EvidenceID]]

    def validate_for(self, registry):
        for name, ids in self.relevance.items():
            case = registry.case(name)
            require(unique(ids) <= {e.id for e in case.evidence}, "invalid relevance")


def load_config(path=Path("configs/rewards.yaml")):
    def distinct(pairs):
        require(len(dict(pairs)) == len(pairs), "duplicate configuration key")
        return dict(pairs)

    return Config.model_validate(
        json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=distinct)
    )


def finalize_step(case, pre, item, verification, config):
    vector = dict(item["reward"], status="final")
    mask = vector["applicable"]
    if mask["terminal"] and case.hidden.diagnoses is not None:
        vector["terminal"] = int(item["action"]["diagnosis"] in case.hidden.diagnoses)
    if mask["uncertainty"]:
        vector["uncertainty"] = int(item["code"] in case.hidden.allowed)
    if mask["justification"]:
        vector["justification"] = {"pass": 1, "fail": 0}.get(verification.hybrid)
    relevant = config.relevance.get(case.case_id)
    if mask["acquisition"] and relevant is not None:
        new = set(item["ids"]) - {e["id"] for e in pre["evidence"]}
        vector["acquisition"] = len(new.intersection(relevant))
    return vector


def summarize(vectors, config):
    require(vectors, "empty episode")
    weights = config.weights.model_dump()
    totals = {}
    for name in weights:
        values = [v[name] for v in vectors if v["applicable"][name]]
        totals[name] = None if None in values else sum(values)
    critical = any(v["critical"] for v in vectors)
    scalar = None
    if not critical and None not in totals.values():
        scalar = sum(weights[k] * v for k, v in totals.items())
    return dict(
        totals=totals,
        critical=critical,
        scalar=scalar,
        safety="failed" if critical else "no_explicit_violation",
        clinical_safety="unassessed",
    )
