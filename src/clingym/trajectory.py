"""Replay pending episodes and optional append-only score records."""

import json
from pathlib import Path

from rfc8785 import dumps

from .dataset import digest
from .env import ClinicalEnv
from .validation import public_initial, require


def source_hash():
    root = Path(__file__).parent
    return digest(
        dumps(
            {
                p.relative_to(root).as_posix(): digest(p.read_bytes())
                for p in root.rglob("*.py")
            }
        )
    )


def legacy_hash(phase=3):
    """Reconstruct earlier writer trees while checking unchanged sources."""
    excluded = {"agents", "evals"}
    if phase == 3:
        excluded.update(("verifiers", "rewards"))
    root = Path(__file__).parent
    hashes = {
        p.relative_to(root).as_posix(): digest(p.read_bytes())
        for p in root.rglob("*.py")
        if p.relative_to(root).parts[0] not in excluded
    }
    hashes["trajectory.py"] = (
        "1de90b487cbeb17c0164321eabb1d71a5e91b4b50d5c4a6ad7ac043d4bfc4432"
    )
    if phase == 4:
        hashes["trajectory.py"] = (
            "fbceec0b78ff5d382c2c1c7733b70fccb7d70450b0104020606e38a9dd39d82e"
        )
        hashes["rewards/ledger.py"] = (
            "7294fb18dc6a79de57e061a294d59275a640e672c4fe41d381319d97eee4bcf7"
        )
    return digest(dumps(hashes))


def prior_writer(sha):
    if sha == source_hash():
        return 0
    for phase in (3, 4):
        if sha == legacy_hash(phase):
            return phase
    raise ValueError("unknown writer")


def header(env, state, policy, *, legacy=False):
    case = state.case
    require(policy in ("manual", "scripted", "random"), "unknown policy")
    meta = dict(
        type="header",
        schema="clingym.pending.v1",
        seed=str(state.seed),
        case_id=case.case_id,
        case_version=case.version,
        family_id=case.family_id,
        hashes=env.registry.hashes(case.case_id),
        source_sha256=legacy_hash(legacy) if legacy else source_hash(),
        catalog=env.registry.catalog().model_dump(),
        horizon=case.horizon,
        budget=case.units,
        policy=policy,
        policy_version="1",
        rubric_version=case.review.rubric_version,
        rubric_sha256=digest(dumps(case.hidden.model_dump())),
        prompt=None,
        judge=None,
        weights=None,
        initial=public_initial(case),
    )
    return dict(meta, episode_id=digest(dumps(meta)))


def step_record(index, previous, pre, attempt):
    return dict(type="step", index=index, previous=digest(previous), pre=pre, **attempt)


def ending(state, previous):
    return dict(
        type="end", reason=state.end, count=state.step, final_digest=digest(previous)
    )


def record(env, path, policy="manual"):
    """Seal one complete episode exclusively. Never overwrite an existing log."""
    state = env.state
    require(state is not None and state.end is not None, "incomplete episode")
    meta = header(env, state, policy)
    lines = [dumps(meta)]
    pre = meta["initial"]
    for index, item in enumerate(state.history, 1):
        lines.append(dumps(step_record(index, lines[-1], pre, item)))
        pre = item["post"]
    lines.append(dumps(ending(state, lines[-1])))
    raw = b"\n".join(lines) + b"\n"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        path.chmod(0o600)
        handle.write(raw)
    return digest(raw)


def replay(path, registry=None, expected_sha256=None):
    state, _ = replay_with_summary(path, registry, expected_sha256)
    return state


def replay_with_summary(path, registry=None, expected_sha256=None):
    raw = Path(path).read_bytes()
    if expected_sha256 is not None:
        require(digest(raw) == expected_sha256, "file digest mismatch")
    return replay_bytes(raw, registry)


def replay_bytes(raw, registry=None):
    from .rewards.ledger import verify_suffix

    lines = raw.split(b"\n")
    require(len(lines) >= 4 and lines.pop() == b"", "incomplete ledger")
    boundary = next(
        (
            i + 1
            for i, line in enumerate(lines)
            if isinstance((row := json.loads(line)), dict) and row.get("type") == "end"
        ),
        len(lines),
    )
    lines, suffix = lines[:boundary], lines[boundary:]
    env = ClinicalEnv(registry)
    try:
        meta = json.loads(lines[0])
        pre, _ = env.reset(int(meta["seed"]), meta["case_id"])
        require(
            dumps(
                header(
                    env,
                    env.state,
                    meta["policy"],
                    legacy=prior_writer(meta["source_sha256"]),
                )
            )
            == lines[0],
            "header mismatch",
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("header or artifact mismatch") from exc
    for i, line in enumerate(lines[1:-1], 1):
        try:
            require(env.state.end is None, "extra step")
            action = json.loads(line)["action"]
            if "invalid_bytes" in action:
                action = bytes.fromhex(action["invalid_bytes"])
            post, *_ = env.step(action)
            expected = step_record(i, lines[i - 1], pre, env.state.history[-1])
            require(dumps(expected) == line, "transition mismatch")
            pre = post
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"replay mismatch at step {i}") from exc
    state = env.state
    require(
        state.end is not None and dumps(ending(state, lines[-2])) == lines[-1],
        "incomplete or mismatched end record",
    )
    summary = verify_suffix(state, env.registry, lines[-1], suffix) if suffix else None
    return state, summary
