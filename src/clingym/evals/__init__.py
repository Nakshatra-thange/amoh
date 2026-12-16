"""Frozen experiment plans and deterministic paired scheduling."""

import json
from pathlib import Path
from random import Random
from typing import Literal

from pydantic import Field, PositiveInt
from rfc8785 import dumps

from ..agents import PROMPT, SCHEMA, Model
from ..dataset import digest, validate_dataset
from ..schemas import Strict, Units
from ..trajectory import source_hash
from ..validation import unique

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"


class Experiment(Strict):
    version: Literal["pilot.v1"]
    seed: Units
    repetitions: PositiveInt
    splits: list[Literal["development", "held-out"]] = Field(min_length=1)
    models: list[Model] = Field(min_length=1)
    timeout_s: PositiveInt
    retries: Units
    tokens_per_run: PositiveInt
    max_input: PositiveInt
    max_output: PositiveInt
    max_requests: PositiveInt
    max_tokens: PositiveInt
    max_usd: float = Field(ge=0)


def load(path):
    def distinct(items):
        unique(k for k, _ in items)
        return dict(items)

    return Experiment.model_validate(
        json.loads(Path(path).read_bytes(), object_pairs_hook=distinct)
    )


def plan(cfg):
    manifest = validate_dataset(DATA)
    unique(cfg.splits)
    unique(m.id for m in cfg.models)
    live = any(m.kind == "openai" for m in cfg.models)
    cases = [r for r in manifest["cases"] if r["split"] in cfg.splits]
    jobs = []
    bound = 0
    cost = 0
    rng = Random(cfg.seed)
    for model in cfg.models:
        for case in cases:
            name = case["case_id"]
            horizon = json.loads((DATA / "cases" / f"{name}.json").read_bytes())[
                "horizon"
            ]
            for rep in range(cfg.repetitions):
                seed = int(digest(dumps([cfg.seed, name, rep]))[:8], 16)
                pair = digest(dumps([model.id, name, rep]))
                arms = ["interactive", "matched"]
                arms.insert(rng.randrange(3), "initial")
                for arm in arms:
                    jobs.append(
                        dict(
                            model=model.id,
                            case=name,
                            family=case["family_id"],
                            split=case["split"],
                            rep=rep,
                            seed=seed,
                            pair=pair,
                            arm=arm,
                            id=digest(dumps([pair, arm])),
                        )
                    )
                calls = (horizon + 2) * (cfg.retries + 1)
                bound += calls
                cost += (
                    calls
                    * (
                        cfg.max_input * model.input_rate
                        + cfg.max_output * model.output_rate
                    )
                    / 1e6
                )
    return dict(
        config=cfg.model_dump(),
        config_hash=digest(dumps(cfg.model_dump())),
        blocked=live,
        request_bound=bound,
        token_bound=bound * (cfg.max_input + cfg.max_output),
        usd_bound=round(cost, 8),
        jobs=jobs,
        source=source_hash(),
        manifest=digest((DATA / "manifests/v1.json").read_bytes()),
        lock=digest((ROOT / "uv.lock").read_bytes()),
        rewards=digest((ROOT / "configs/rewards.yaml").read_bytes()),
        prompt=digest(dumps([PROMPT, SCHEMA])),
        decoding="provider defaults; JSON object",
    )
