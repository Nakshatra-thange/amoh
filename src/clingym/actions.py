"""Policy wire grammar. Parsing never consults an episode."""

import json
from typing import Annotated, Literal

from pydantic import Field, TypeAdapter, field_validator

from .schemas import Catalog, Diagnosis, Key, Strict
from .validation import require, unique


class Decision(Strict):
    refs: list[Annotated[str, Field(min_length=1)]]
    reason: str

    @field_validator("reason")
    @classmethod
    def nonblank(cls, value):
        require(value.strip(), "empty justification")
        return value


class Update(Decision):
    kind: Literal["update_differential"]
    ranked: list[Diagnosis] = Field(min_length=1)


class Commit(Decision):
    kind: Literal["commit"]
    diagnosis: Diagnosis
    confidence: Annotated[int | float, Field(ge=0, le=1)] | None


class Abstain(Decision):
    kind: Literal["defer", "escalate"]


Action = Annotated[Key | Update | Commit | Abstain, Field(discriminator="kind")]
_parser = TypeAdapter(Action)


def _object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate keys")
    return obj


def parse_action(raw, catalog: Catalog):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    if isinstance(raw, str):
        raw = json.loads(raw, object_pairs_hook=_object)
    require(type(raw) is dict, "expected JSON object")
    require(
        type(raw.get("confidence")) in (int, float, type(None)),
        "expected native JSON number or null",
    )
    action = _parser.validate_python(raw, strict=True)
    if isinstance(action, Key):
        require(catalog.targets.get(action.target) == action.kind, "unknown target")
    else:
        unique(action.refs)
        if isinstance(action, Update):
            require(unique(action.ranked) <= catalog.diagnoses.keys(), "unknown rank")
        if isinstance(action, Commit):
            require(action.diagnosis in catalog.diagnoses, "unknown diagnosis")
    return action


def attempt(raw, catalog):
    """Keep malformed wire input replayable, including invalid UTF-8."""
    try:
        require(type(raw) in (bytes, str, dict), "expected JSON object")
        action = parse_action(raw, catalog)
        wire = action.model_dump()
        json.dumps(wire, ensure_ascii=False).encode()
        return action, wire
    except (ValueError, TypeError, RecursionError):
        if isinstance(raw, bytes):
            return None, {"invalid_bytes": raw.hex()}
        if not isinstance(raw, str):
            try:
                # Non-wire Python types (e.g. tuples) can serialize as valid
                # lists. Keep invalid native objects outside the JSON grammar.
                raw = "invalid-python:" + json.dumps(raw, sort_keys=True)
            except (ValueError, TypeError, RecursionError):
                raw = "<non-JSON input>"
        return None, {"invalid_bytes": raw.encode("utf8", "surrogatepass").hex()}
