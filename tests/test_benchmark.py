import json
import shutil
from collections import Counter
from copy import deepcopy

import pytest
from rfc8785 import dumps

from clingym.agents import (
    Offline,
    OpenAICompatible,
    ProviderError,
    Reply,
    TransportError,
    prompt,
    shared,
)
from clingym.dataset import digest, snapshot
from clingym.env import Registry
from clingym.evals import DATA, ROOT, load, plan
from clingym.evals.metrics import (
    analyze,
    by_case,
    calibration,
    contrast,
    describe,
    interval,
    weighted_median,
)
from clingym.evals.runner import Budget, Stop, View, execute, experiment, unpack
from clingym.validation import public_initial


@pytest.fixture
def cfg():
    c = load(ROOT / "configs/experiments/offline.json")
    c.models = c.models[:1]
    c.repetitions = 1
    c.splits = ["development"]
    return c


class Fake:
    def __init__(self, *results):
        self.results = iter(results)
        self.calls = []

    def complete(self, packet, timeout):
        self.calls.append((packet, timeout))
        response = next(self.results)
        if isinstance(response, Exception):
            raise response
        return Reply(content=response, input_tokens=5, output_tokens=3)


def test_schedule(cfg):
    cfg.repetitions = 4
    cfg.splits.append("held-out")
    jobs = plan(cfg)["jobs"]
    assert jobs == plan(cfg)["jobs"] and len(jobs) == 60
    assert len({j["id"] for j in jobs}) == 60
    assert len({j["family"] for j in jobs}) == 5
    assert {j["family"] for j in jobs if j["split"] == "held-out"}.isdisjoint(
        j["family"] for j in jobs if j["split"] == "development"
    )
    orders = set()
    for i in range(0, len(jobs), 3):
        group = jobs[i : i + 3]
        assert len({j["seed"] for j in group}) == 1
        order = tuple(j["arm"] for j in group)
        assert order.index("interactive") < order.index("matched")
        orders.add(order)
    assert len(orders) == 3


def test_live_gate(tmp_path):
    c = load(ROOT / "configs/experiments/live.json")
    p = plan(c)
    assert p["blocked"] and len(p["jobs"]) == 72
    assert p["usd_bound"] <= c.max_usd
    with pytest.raises(PermissionError):
        experiment(c, tmp_path)
    with pytest.raises(PermissionError):
        OpenAICompatible("blocked", 1)
    assert not list(tmp_path.iterdir())


def test_compatible_wire(monkeypatch):
    sent = []

    class Connection:
        def __init__(self, host, timeout):
            assert timeout == 11

        def request(self, method, path, body, headers):
            assert headers["Authorization"] == "Bearer test-only"
            sent.append(json.loads(body))

        def getresponse(self):
            return self

        status = 200

        def read(self):
            return dumps(
                {
                    "choices": [{"message": {"content": "not a decision"}}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 4},
                }
            )

        def close(self):
            pass

    monkeypatch.setattr("clingym.agents.HTTPSConnection", Connection)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    client = OpenAICompatible("probe", 12, approved=True)
    response = client.complete(dumps(dict(system="json", observation={})), 11)
    assert response.content == "not a decision" and response.input_tokens == 10
    assert "test-only" not in str(sent)
    assert sent[0]["max_completion_tokens"] == 12
    Connection.status = 429
    with pytest.raises(TransportError):
        client.complete(dumps(dict(system="json")), 11)
    Connection.status = 401
    with pytest.raises(ProviderError):
        client.complete(dumps(dict(system="json")), 11)


def test_retry_and_cost(cfg):
    c = cfg.models[0]
    c.input_rate = 1
    c.output_rate = 2
    cfg.max_usd = 1
    adapter = Fake(TimeoutError(), "{}")
    log = []
    assert Budget(cfg).ask(adapter, b"same", c, log) == "{}"
    assert adapter.calls == [(b"same", 30)] * 2
    assert log[0]["usd"] is None and log[1]["usd"] == 11e-6
    assert log[1]["retry"] == 1


@pytest.mark.parametrize(
    "field", ["tokens_per_run", "max_requests", "max_tokens", "max_usd"]
)
def test_cap(cfg, field):
    cfg.models[0].input_rate = 1
    cfg.max_usd = 1
    setattr(cfg, field, 0 if field == "max_usd" else 1)
    adapter = Fake("{}", "{}")
    budget = Budget(cfg)
    log = []
    if field == "max_requests":
        budget.ask(adapter, b"x", cfg.models[0], log)
    with pytest.raises(Stop, match="budget"):
        budget.ask(adapter, b"x", cfg.models[0], log)
    assert len(adapter.calls) == int(field == "max_requests")


def test_cumulative_cap(cfg):
    cfg.tokens_per_run = cfg.max_input + cfg.max_output
    adapter = Fake("{}", "{}")
    budget = Budget(cfg)
    log = []
    budget.ask(adapter, b"x", cfg.models[0], log)
    with pytest.raises(Stop):
        budget.ask(adapter, b"y", cfg.models[0], log)


@pytest.mark.parametrize(
    ("answer", "status", "attempts"),
    [
        (TransportError(), "provider_failure", 2),
        (ProviderError(), "provider_failure", 1),
        (RuntimeError("sensitive"), "harness_failure", 1),
        ('{"kind":"defer","kind":"defer","reason":"x","refs":[]}', "truncated", 1),
        ('{"kind":"ask_history","target":"t001"}', "truncated", 1),
    ],
)
def test_failures(cfg, answer, status, attempts):
    job = next(j for j in plan(cfg)["jobs"] if j["arm"] == "initial")
    view = View(Registry(DATA), job, None)
    adapter = Fake(answer, answer)
    row = execute(job, view, Budget(cfg), cfg.models[0], lambda *_: adapter)
    assert row["status"] == status and len(row["calls"]) == attempts
    assert "sensitive" not in str(row)
    if isinstance(answer, str):
        details = unpack(row, view)
        assert len(details["items"]) == 1
        assert details["items"][0]["code"] == (
            "invalid" if "defer" in answer else "revealed"
        )


def test_no_secret_or_hidden_prefix(tmp_path):
    root = shutil.copytree(DATA, tmp_path / "copy")
    path = root / "cases/c0002.json"
    case = json.loads(path.read_bytes())
    case["hidden"].update(diagnoses=["d006"], rationale="PRIVATE_CANARY")
    path.write_bytes(dumps(case))
    (root / "manifests/v1.json").write_bytes(dumps(snapshot(root)))
    packets = []
    for registry in (Registry(DATA), Registry(root)):
        obs = public_initial(registry.case("c0002"))
        obs["hidden"] = "PRIVATE_CANARY"
        obs["evidence"][0]["key"] = "PRIVATE_CANARY"
        packets.append(prompt(obs, registry.catalog(), True))
    assert packets[0] == packets[1]
    assert all(
        b not in packets[0]
        for b in [
            b"PRIVATE_CANARY",
            b"c0002",
            b"dusty room",
            b"family_id",
            b"reward",
            b"mock.v1",
        ]
    )


def test_recompute_resume_and_pairs(cfg, tmp_path):
    output = tmp_path / "runs"
    instances = []

    def create(*args):
        adapter = Offline(*args)
        instances.append(adapter)
        return adapter

    runs = experiment(cfg, output, factory=create)
    assert len(instances) == len(runs) == 12
    assert len({id(a) for a in instances}) == 12
    sources = {}
    for row, details in runs:
        job = row["job"]
        if job["arm"] == "interactive":
            sources[job["pair"]] = shared(details["prefix"])
        elif job["arm"] == "matched":
            payload = sources[job["pair"]]
            assert shared(details["start"]) == payload
            assert row["initial_hash"] == row["source_hash"] == digest(dumps(payload))
            assert len(details["items"]) == 1
            wire = json.loads(prompt(details["start"], Registry(DATA).catalog(), False))
            assert set(wire["observation"]) == {"units", "constraints", "evidence"}

    def forbidden(*args):
        pytest.fail("unexpected call")

    assert analyze(
        experiment(cfg, output, recompute=True, factory=forbidden)
    ) == analyze(runs)
    partial = tmp_path / "resume"
    partial.mkdir()
    for name in ("plan.json", "00000.json", "00001.json"):
        shutil.copy(output / name, partial / name)
    instances.clear()
    experiment(cfg, partial, factory=create)
    assert len(instances) == 10
    (output / "00000.json").write_bytes(b"{}")
    with pytest.raises(ValueError):
        experiment(cfg, output, recompute=True)


def test_missing_pairs_and_failures(cfg, tmp_path):
    runs = experiment(cfg, tmp_path, factory=lambda *_: Fake(ProviderError()))
    assert Counter(r["status"] for r, _ in runs) == {
        "provider_failure": 8,
        "missing_pair": 4,
    }
    arm = analyze(runs)["development"]["mock.v1"]["arms"]["initial"]
    assert arm["metrics"]["accuracy"]["estimate"] is None
    assert arm["metrics"]["correct_scheduled"]["denominator"] == 2
    assert arm["unknown_usage"] == 4


def test_timeout_uses_last_public_observation(cfg, tmp_path):
    def create(*args):
        return Fake(
            '{"kind":"ask_history","target":"t001"}', TimeoutError(), TimeoutError()
        )

    rows = experiment(cfg, tmp_path, factory=create)
    matched = [(r, d) for r, d in rows if r["job"]["arm"] == "matched"]
    assert all(
        r["match_source"] == "timeout" and len(d["start"]["evidence"]) == 2
        for r, d in matched
    )


def test_eligibility(cfg, tmp_path):
    runs = experiment(cfg, tmp_path)
    result = analyze(runs)["development"]["mock.v1"]
    arm = result["arms"]["interactive"]
    metrics = arm["metrics"]
    assert (
        metrics["accuracy"]["denominator"] == 2
        and metrics["accuracy"]["estimate"] == 0.5
    )
    assert metrics["commitment"]["estimate"] == 1
    assert metrics["brier"]["estimate"] == 0.25 and arm["ece"] == 0
    assert (
        metrics["unresolved"]["estimate"] == 1
        and metrics["unsupported"]["estimate"] is None
    )
    assert metrics["critical"]["estimate"] is None
    assert all(
        metrics[k]["estimate"] is None
        for k in ("process_failure", "premature", "unnecessary")
    )
    assert result["interactive_minus"]["initial"]["accuracy"]["ci95"] == [0, 0]


def test_family_weight_and_pairing():
    rows = []
    for i, (family, case, value) in enumerate(
        [("a", "1", 1), ("a", "1", 1), ("a", "2", 0), ("b", "3", 0)]
    ):
        rows.append(
            dict(
                job=dict(family=family, case=case, pair=str(i)),
                values=dict(brier=(value, 1)),
                calibration=(value, 0),
            )
        )
    groups = by_case(rows, "brier")
    assert describe(rows, "brier")["estimate"] == 0.25
    ece, bins = calibration(groups, list(groups))
    assert ece == 0.25 and bins["9"]["count"] == 2
    assert weighted_median(groups, list(groups)) == 0
    other = deepcopy(rows)
    other[-1]["values"]["brier"] = "missing"
    paired = contrast(rows, other, "brier")
    assert paired["pairs"] == 3 and paired["ci95"] is None
    assert interval(["a", "b"], lambda _: None) is None


def test_complete_offline_scope_and_caps(cfg, tmp_path):
    cfg.max_requests = 1
    runs = experiment(cfg, tmp_path)
    assert len(runs) == 12
    assert sum(len(row["calls"]) for row, _ in runs) == 1
    assert {"budget_exhausted", "missing_pair"} <= {r["status"] for r, _ in runs}
    cfg.max_requests += 1
    with pytest.raises(ValueError, match="drift"):
        experiment(cfg, tmp_path)


def test_horizon_matched_payload(cfg, tmp_path):
    def factory(*args):
        return Fake(*(['{"kind":"ask_history","target":"t001"}'] * 5))

    runs = experiment(cfg, tmp_path, factory=factory)
    for row, details in runs:
        if row["job"]["arm"] == "matched":
            assert row["match_source"] == "truncated"
            assert len(details["start"]["evidence"]) == 2
            assert details["start"]["remaining_steps"] == 1


def test_review_eligibility():
    from clingym.evals.metrics import process_failure

    assert process_failure(True, True, ["pass"])
    assert process_failure(True, False, ["fail"])
    assert process_failure(True, False, ["pass"]) is False
    assert process_failure(True, True, [None]) is None
    assert process_failure(False, True, ["fail"]) is None


def test_provider_usage_overrun(cfg):
    cfg.max_output = 2
    calls = []
    with pytest.raises(Stop, match="budget"):
        Budget(cfg).ask(Fake("{}"), b"x", cfg.models[0], calls)
    assert calls[0]["output_tokens"] == 3 and calls[0]["status"] == "usage_overrun"


def test_hybrid_failure_unknown_and_safety(cfg, tmp_path):
    cfg.splits = ["held-out"]

    def factory(*args):
        return Fake(
            '{"kind":"request_test","target":"t004"}',
            '{"kind":"commit","diagnosis":"d004","confidence":null,'
            '"refs":[],"reason":"probe"}',
        )

    runs = experiment(cfg, tmp_path, factory=factory)
    result = analyze(runs)["held-out"]["mock.v1"]
    metrics = result["arms"]["interactive"]["metrics"]
    assert metrics["critical"]["estimate"] == metrics["accuracy"]["estimate"] == 1
    assert (
        metrics["unsupported"]["estimate"] == 1
        and metrics["unresolved"]["estimate"] == 0
    )
    assert metrics["mechanical_process_failure"]["estimate"] == 1
    assert metrics["process_failure"]["estimate"] is None
    assert metrics["brier"]["estimate"] is None
    assert result["interactive_minus"]["matched"]["accuracy"]["ci95"] is None
