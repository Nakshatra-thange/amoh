"""Sequential, resumable private benchmark archives. No provider during replay."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from rfc8785 import dumps

from ..agents import Offline, ProviderError, Reply, TransportError, prompt, shared
from ..dataset import digest
from ..env import ClinicalEnv, Registry
from ..rewards import load_config
from ..rewards.ledger import finalize
from ..trajectory import record, replay_bytes
from ..validation import require
from . import DATA, ROOT, plan

BEHAVIOR = ("completed", "truncated")


class View:
    """A one-attempt experiment overlay on detached, validated cases."""

    def __init__(self, registry, job, matched):
        self.registry = registry
        self.job = job
        self.matched = matched

    def case(self, name):
        case = self.registry.case(name)
        if self.job["arm"] != "interactive":
            case.horizon = 1
        if name == self.job["case"] and self.matched is not None:
            case.initial = [e["id"] for e in self.matched["evidence"]]
            case.units = self.matched["units"]
        return case

    def catalog(self):
        return self.registry.catalog()

    def hashes(self, name):
        return dict(
            self.registry.hashes(name),
            experiment_view=digest(dumps([self.job, self.matched])),
        )


class Stop(Exception):
    pass


class Budget:
    def __init__(self, cfg):
        self.cfg = cfg
        self.calls = self.tokens = self.usd = 0

    def add(self, row):
        self.calls += 1
        self.tokens += row["reserved_tokens"]
        self.usd += row["reserved_usd"]

    def ask(self, adapter, packet, model, log):
        cfg = self.cfg
        maximum = cfg.max_input + cfg.max_output
        charge = (
            model.input_rate * cfg.max_input + model.output_rate * cfg.max_output
        ) / 1e6
        for retry in range(cfg.retries + 1):
            if (
                len(packet) + 64 > cfg.max_input
                or self.calls >= cfg.max_requests
                or self.tokens + maximum > cfg.max_tokens
                or sum(a["reserved_tokens"] for a in log) + maximum > cfg.tokens_per_run
                or self.usd + charge > cfg.max_usd
            ):
                raise Stop("budget_exhausted")
            row = dict(
                retry=retry,
                prompt_hash=digest(packet),
                reserved_tokens=maximum,
                reserved_usd=charge,
                input_tokens=None,
                output_tokens=None,
                usd=None,
            )
            start = perf_counter_ns()
            try:
                result = adapter.complete(packet, cfg.timeout_s)
                if not isinstance(result, Reply):
                    raise ProviderError
                cost = (
                    result.input_tokens * model.input_rate
                    + result.output_tokens * model.output_rate
                ) / 1e6
                row.update(
                    input_tokens=result.input_tokens,
                    output_tokens=result.output_tokens,
                    usd=cost,
                    reserved_usd=cost,
                    reserved_tokens=result.input_tokens + result.output_tokens,
                    status="received",
                )
                if (
                    result.input_tokens > cfg.max_input
                    or result.output_tokens > cfg.max_output
                ):
                    row["status"] = "usage_overrun"
                    raise Stop("budget_exhausted")
                return result.content
            except (TransportError, TimeoutError) as exc:
                row["status"] = (
                    "timeout" if isinstance(exc, TimeoutError) else "transport"
                )
                if retry == cfg.retries:
                    raise Stop("provider_failure") from None
            except ProviderError:
                row["status"] = "provider_error"
                raise Stop("provider_failure") from None
            except Stop:
                raise
            except Exception:
                row["status"] = "harness_error"
                raise Stop("harness_failure") from None
            finally:
                row["latency_ns"] = perf_counter_ns() - start
                log.append(row)
                self.add(row)


def execute(job, view, budget, model, factory=Offline):
    env = ClinicalEnv(view)
    obs, _ = env.reset(job["seed"], job["case"])
    if view.matched is not None:
        require(dumps(shared(obs)) == dumps(view.matched), "matched payload mismatch")
    log = []
    outcome = dict(job=job, calls=log, initial_hash=digest(dumps(shared(obs))))
    try:
        adapter = factory(model.kind, job["seed"], view.catalog())
        while True:
            packet = prompt(obs, view.catalog(), job["arm"] == "interactive")
            raw = budget.ask(adapter, packet, model, log)
            obs, _, term, trunc, _ = env.step(raw)
            if term or trunc:
                break
        with TemporaryDirectory() as tmp:
            p, q = Path(tmp) / "pending", Path(tmp) / "final"
            record(
                env, p, model.kind if model.kind in ("scripted", "random") else "manual"
            )
            sha, _ = finalize(
                p, q, registry=view, config=load_config(ROOT / "configs/rewards.yaml")
            )
            outcome.update(
                status="completed" if term else "truncated",
                reason=env.state.end,
                sha=sha,
                ledger=q.read_text(encoding="utf8"),
            )
    except Stop as exc:
        reason = log[-1]["status"] if log else "cap"
        if str(exc) == "budget_exhausted" and reason != "usage_overrun":
            reason = "cap"
        outcome.update(status=str(exc), reason=reason)
    except Exception:
        outcome.update(status="harness_failure", reason="internal")
    if outcome["status"] not in BEHAVIOR:
        outcome["partial"] = env.state.history
    return outcome


def unpack(row, view):
    """Validate all archived transitions and derive the last public prefix."""
    job = row["job"]
    if row["status"] == "missing_pair":
        return None
    env = ClinicalEnv(view)
    start, _ = env.reset(job["seed"], job["case"])
    require(row["initial_hash"] == digest(dumps(shared(start))), "initial mismatch")
    if view.matched is not None:
        require(shared(start) == view.matched, "mismatched evidence")
    scores = []
    if row["status"] in BEHAVIOR:
        raw = row["ledger"].encode()
        require(digest(raw) == row["sha"], "trajectory drift")
        state, summary = replay_bytes(raw, view)
        require(
            summary
            and state.case.case_id == job["case"]
            and state.seed == job["seed"]
            and state.end == row["reason"]
            and (state.end == "limit") == (row["status"] == "truncated"),
            "wrong trajectory",
        )
        items = state.history
        scores = [r for r in map(json.loads, raw.splitlines()) if r["type"] == "score"]
    else:
        items = row["partial"]
        for item in items:
            action = item["action"]
            if "invalid_bytes" in action:
                action = bytes.fromhex(action["invalid_bytes"])
            env.step(action)
        require(dumps(env.state.history) == dumps(items), "partial mismatch")
    obs = start
    for call in row["calls"]:
        packet = prompt(obs, view.catalog(), job["arm"] == "interactive")
        require(call["prompt_hash"] == digest(packet), "prompt mismatch")
        if call["status"] == "received":
            require(obs["step"] < len(items), "unrecorded response")
            obs = items[obs["step"]]["post"]
    require(obs["step"] == len(items), "attempt mismatch")
    prefix = ([start] + [i["post"] for i in items])[
        -2 if row["status"] == "completed" else -1
    ]
    return dict(start=start, prefix=prefix, items=items, scores=scores)


def save(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_bytes(dumps(obj))
    temp.chmod(0o600)
    temp.replace(path)


def experiment(cfg, directory, *, recompute=False, factory=Offline):
    frozen = plan(cfg)
    if frozen["blocked"]:
        raise PermissionError(
            "live gate closed: rights, provider and budget unapproved"
        )
    root = Path(directory)
    planfile = root / "plan.json"
    if not recompute:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
    recompute = recompute or (root / "seal.json").exists()
    if planfile.exists() or recompute:
        require(planfile.read_bytes() == dumps(frozen), "experiment drift")
    else:
        require(not any(root.iterdir()), "nonempty output")
        save(planfile, frozen)
    chain = digest(dumps(frozen))
    registry = Registry(DATA)
    budget = Budget(cfg)
    pairs = {}
    runs = []
    checkpoints = sorted(root.glob("[0-9]*.json"))
    require(
        [p.name for p in checkpoints]
        == [f"{i:05}.json" for i in range(len(checkpoints))]
        and len(checkpoints) <= len(frozen["jobs"]),
        "noncontiguous checkpoint",
    )
    for index, job in enumerate(frozen["jobs"]):
        pair = job["pair"]
        matched = job["arm"] == "matched"
        source = pairs.get(pair) if matched else None
        view = View(registry, job, source[0] if source else None)
        path = root / f"{index:05}.json"
        if path.exists() or recompute:
            raw = path.read_bytes()
            row = json.loads(raw)
            require(
                isinstance(row, dict)
                and raw == dumps(row)
                and row.get("job") == job
                and row.get("previous") == chain
                and "checksum" in row
                and row["checksum"]
                == digest(dumps({k: v for k, v in row.items() if k != "checksum"})),
                "corrupt schedule",
            )
            for call in row["calls"]:
                budget.add(call)
        else:
            if matched and not source:
                row = dict(
                    job=job,
                    status="missing_pair",
                    reason="interactive_failed",
                    calls=[],
                )
            else:
                model = next(m for m in cfg.models if m.id == job["model"])
                row = execute(job, view, budget, model, factory)
            row.update(
                previous=chain,
                match_source=source[1] if source else None,
                source_hash=digest(dumps(source[0])) if source else None,
            )
            row["checksum"] = digest(dumps(row))
            save(path, row)
        chain = row.pop("checksum")
        require(chain == digest(dumps(row)), "run checksum mismatch")
        require(
            (matched and not source) == (row["status"] == "missing_pair")
            and row["match_source"] == (source[1] if source else None),
            "pair drift",
        )
        if matched and source:
            require(
                row["initial_hash"] == row["source_hash"] == digest(dumps(source[0])),
                "matched hash mismatch",
            )
        details = unpack(row, view)
        if job["arm"] == "interactive" and (
            row["status"] in BEHAVIOR or row["reason"] == "timeout"
        ):
            source_status = "timeout" if row["reason"] == "timeout" else row["status"]
            pairs[pair] = (shared(details["prefix"]), source_status)
        row.pop("ledger", None)
        runs.append((row, details))
    seal = root / "seal.json"
    if seal.exists() or recompute:
        require(seal.read_bytes() == dumps(chain), "seal mismatch")
    else:
        save(seal, chain)
    return runs
