"""Derive a scored archive by extending, never modifying, a sealed episode."""

import json
from pathlib import Path

from rfc8785 import dumps

from ..dataset import digest
from ..env import Registry
from ..trajectory import legacy_hash, replay_bytes, replay_with_summary, source_hash
from ..validation import public_initial, require
from ..verifiers import verify
from ..verifiers.judge import PROMPT, RUBRIC, Response
from . import Config, finalize_step, load_config, summarize


def score_header(previous, config, judge, legacy=False):
    require(type(judge) is str and judge.strip(), "missing judge version")
    weights = config.model_dump()
    return dumps(
        dict(
            type="scoring",
            schema="clingym.scores.v1",
            previous=digest(previous),
            source_sha256=legacy_hash(4) if legacy else source_hash(),
            judge=judge,
            prompt=PROMPT,
            rubric=dict(RUBRIC),
            prompt_sha256=digest(dumps(PROMPT)),
            rubric_sha256=digest(dumps(dict(RUBRIC))),
            config=weights,
            config_sha256=digest(dumps(weights)),
        )
    )


def score_lines(state, end, config, judge, provider=None, archive=None):
    legacy = (
        archive is not None and json.loads(archive[0])["source_sha256"] != source_hash()
    )
    previous = score_header(end, config, judge, legacy)
    yield previous
    vectors = []
    pre = public_initial(state.case)
    for index, item in enumerate(state.history, 1):
        response = None
        if archive is not None:
            stored = json.loads(archive[index])["verification"]["response"]
            if item["reward"]["applicable"]["justification"]:
                require(stored is not None, "missing archived response")
            if stored is not None:
                response = Response.model_validate(stored)
        result = verify(pre, item, provider, archived=response)
        vector = finalize_step(state.case, pre, item, result, config)
        vectors.append(vector)
        previous = dumps(
            dict(
                type="score",
                index=index,
                previous=digest(previous),
                verification=result.model_dump(),
                reward=vector,
            )
        )
        yield previous
        pre = item["post"]
    yield dumps(
        dict(
            type="score_end",
            count=state.step,
            previous=digest(previous),
            **summarize(vectors, config),
        )
    )


def verify_suffix(state, registry, end, lines):
    require(len(lines) == state.step + 2, "missing or extra score records")
    try:
        header = json.loads(lines[0])
        config = Config.model_validate(header["config"])
        config.validate_for(registry)
        expected = score_lines(state, end, config, header["judge"], archive=lines)
        for index, line in enumerate(expected):
            require(line == lines[index], f"score mismatch at record {index}")
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("invalid score archive") from exc
    return json.loads(lines[-1])


def finalize(source, destination, *, registry=None, config=None, provider=None):
    registry = registry or Registry()
    raw = Path(source).read_bytes()
    state, prior = replay_bytes(raw, registry)
    require(prior is None, "episode already scored")
    config = (
        load_config() if config is None else Config.model_validate(config.model_dump())
    )
    config.validate_for(registry)
    judge = "unavailable" if provider is None else provider.version
    path = Path(destination)
    if path.exists():
        raise FileExistsError("score destination exists")
    lines = list(score_lines(state, raw.splitlines()[-1], config, judge, provider))
    result = raw + b"\n".join(lines) + b"\n"
    # Verify an archived-response round trip before publishing any bytes.
    _, summary = replay_bytes(result, registry)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        path.chmod(0o600)
        handle.write(result)
    return digest(result), summary


def replay_scored(path, registry=None, expected_sha256=None):
    _, summary = replay_with_summary(path, registry, expected_sha256)
    require(summary is not None, "pending episode")
    return summary
