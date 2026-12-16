"""Strict authoring models for synthetic engineering fixtures, version 1."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(pattern=r"^\S(?:.*\S)?$")]
EvidenceID = Annotated[str, Field(pattern=r"^e[0-9]{3}$")]
Target = Annotated[str, Field(pattern=r"^t[0-9]{3}$")]
Diagnosis = Annotated[str, Field(pattern=r"^d[0-9]{3}$")]
Units = Annotated[int, Field(ge=0)]
Acquisition = Literal["ask_history", "request_exam", "request_test"]
Disposition = Literal["commit", "defer", "escalate"]
Kind = Acquisition | Disposition | Literal["update_differential"]


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)


class Catalog(Strict):
    version: Literal["1.0.0"]
    targets: dict[Target, Acquisition]
    diagnoses: dict[Diagnosis, Text]
    actions: list[Kind]


class Assessment(Strict):
    reviewer_id: Text
    qualifications: Text
    conflicts: Text
    date: Annotated[str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]
    decision: Literal["accept", "reject", "uncertain"]
    rationale: Text


class Review(Strict):
    status: Literal["provisional", "under_review", "reviewed", "disputed", "retired"]
    rubric_version: Literal["1.0.0"]
    reviewers: list[Assessment]
    adjudication: Assessment | None


class Source(Strict):
    origin: Literal["synthetic"]
    creator: Literal["Codex (GPT-6)"]
    created: Literal["2026-12-16"]
    artifact: Annotated[str, Field(pattern=r"^s[0-9]{4}$")]
    prompt_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    settings: Text
    assumptions: Text
    license: Literal["internal-engineering-only"]
    terms: Literal["docs/dataset_card.md#permissions"]
    permissions: list[Literal["local-validation", "local-edit"]]
    release: Literal["pending-steward-review"]


class Evidence(Strict):
    id: EvidenceID
    text: Text
    finding: Literal["reported", "negative", "missing"]
    fact: Annotated[str, Field(pattern=r"^[a-z_]+$")]


class Key(Strict):
    kind: Acquisition
    target: Target


class Branch(Key):
    provenance: Literal["observed", "authored", "evidence-backed", "unknown"]
    source: Text | None
    assumptions: Text
    requires: list[EvidenceID]
    outputs: list[EvidenceID]
    available: bool
    cost: Units
    prefix: list[Key] | None = None
    locator: Text | None = None
    applicability: Text | None = None

    @model_validator(mode="after")
    def support(self):
        if self.provenance == "unknown":
            if self.outputs or self.source is not None or self.cost:
                raise ValueError("unknown cannot reveal, cite or charge")
        elif not self.outputs or not self.source:
            raise ValueError("supported branches require outputs and attribution")
        if (self.prefix is not None) != (self.provenance == "observed"):
            raise ValueError("only observed paths require a prefix")
        if self.provenance == "evidence-backed":
            if not self.locator or not self.applicability:
                raise ValueError("missing passage or applicability review")
        elif self.locator or self.applicability:
            raise ValueError("unexpected external reference")
        return self


class Rule(Strict):
    id: Annotated[str, Field(pattern=r"^r[0-9]{3}$")]
    text: Text
    kinds: list[Kind] = Field(min_length=1)
    target: Target | None
    diagnosis: Diagnosis | None
    required: list[EvidenceID]
    forbidden: list[EvidenceID]
    disclosure: list[EvidenceID]
    severity: Literal["block", "critical"]
    rationale: Text
    review: Review


class Hidden(Strict):
    diagnoses: Annotated[list[Diagnosis], Field(min_length=1)] | None
    allowed: list[Disposition] = Field(min_length=1)
    readiness: (
        Annotated[
            list[Annotated[list[EvidenceID], Field(min_length=1)]], Field(min_length=1)
        ]
        | None
    )
    rationale: Text


class Case(Strict):
    version: Literal["1.0.0"]
    catalog_version: Literal["1.0.0"]
    case_id: Annotated[str, Field(pattern=r"^c[0-9]{4}$")]
    family_id: Annotated[str, Field(pattern=r"^f[0-9]{4}$")]
    population: Literal["adult-outpatient"]
    source: Source
    review: Review
    initial: list[EvidenceID] = Field(min_length=1)
    evidence: list[Evidence] = Field(min_length=1)
    constraints: list[Rule]
    branches: list[Branch] = Field(min_length=1)
    units: Units
    horizon: int = Field(gt=0)
    hidden: Hidden
