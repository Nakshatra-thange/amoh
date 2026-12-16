import json
import shutil
from decimal import Decimal
from pathlib import Path

import pytest
from gymnasium.utils.env_checker import check_env

from clingym.dataset import snapshot
from clingym.env import ClinicalEnv, EpisodeClosed, Registry
from clingym.env.gym import ClinGym
from clingym.policies import RandomPolicy, scripted
from clingym.trajectory import record, replay

ROOT = Path(__file__).resolve().parents[1] / "data"
CASES = [p.stem for p in sorted((ROOT / "cases").glob("*.json"))]
HISTORY = dict(kind="ask_history", target="t001")
FOLLOW = dict(kind="ask_history", target="t002")
EXAM = dict(kind="request_exam", target="t003")
TEST = dict(kind="request_test", target="t004")
COMMIT = dict(
    kind="commit", diagnosis="d001", confidence=0.63, refs=["e999"], reason="probe"
)
UPDATE = dict(
    kind="update_differential", ranked=["d002", "d001"], refs=[], reason="probe"
)
DEFER = dict(kind="defer", refs=[], reason="probe")


@pytest.fixture(scope="module")
def registry():
    return Registry(ROOT)


@pytest.fixture
def env(registry):
    e = ClinicalEnv(registry)
    e.reset(17, "c0005")
    return e


@pytest.fixture
def variant(tmp_path):
    root = shutil.copytree(ROOT, tmp_path / "data")

    def change(name, edit):
        path = root / "cases" / f"{name}.json"
        obj = json.loads(path.read_bytes())
        edit(obj)
        path.write_text(json.dumps(obj))
        (root / "manifests/v1.json").write_text(json.dumps(snapshot(root)))
        return Registry(root)

    return change


def test_reset_isolation(env):
    obs, info = env.reset(0, "c0005")
    assert info == {"reason": None, "spent": 0}
    obs["evidence"].clear()
    env.registry.case("c0005").initial.clear()
    env.registry.catalog().targets.clear()
    env.step(TEST)
    env.step(UPDATE)
    env.step(HISTORY)
    env.step(EXAM)
    assert env.state.differential == UPDATE["ranked"] and env.state.critical
    assert env.state.units == 0
    previous = env.state
    for seed, name in [(0, "absent"), (-1, "c0001"), (True, "c0001"), ("2", "c0001")]:
        with pytest.raises(ValueError):
            env.reset(seed, name)
        assert env.state == previous
    obs, _ = env.reset(2, "c0001")
    assert len(obs["evidence"]) == 1 and not obs["constraints"]
    assert env.state.step == 0 and env.state.differential is None
    assert not env.state.critical and env.state.units == 2
    with pytest.raises(EpisodeClosed):
        ClinicalEnv(env.registry).step(DEFER)


@pytest.mark.parametrize(
    "bad",
    [
        "{",
        b"\xff",
        '{"kind":"defer","kind":"defer","refs":[],"reason":"x"}',
        None,
        [],
        {},
        dict(HISTORY, target="t002", kind="request_exam"),
        dict(HISTORY, target="t999"),
        dict(TEST, extra=True),
        dict(COMMIT, diagnosis="d999"),
        dict(COMMIT, confidence=True),
        dict(COMMIT, confidence=Decimal("0.5")),
        dict(COMMIT, confidence="0.4"),
        dict(COMMIT, confidence=1.1),
        dict(COMMIT, confidence=-1),
        dict(COMMIT, confidence=float("nan")),
        dict(COMMIT, confidence=float("inf")),
        dict(DEFER, reason=" "),
        dict(DEFER, refs=[2]),
        dict(DEFER, refs=["a", "a"]),
        dict(DEFER, refs=("a",)),
        dict(UPDATE, ranked=[]),
        dict(UPDATE, ranked=["d999"]),
        dict(UPDATE, ranked=["d001", "d001"]),
        dict(DEFER, kind="prescribe"),
    ],
)
def test_invalid_attempt(env, bad, tmp_path):
    before = env.state
    obs, reward, term, trunc, info = env.step(bad)
    assert obs["event"] == {"code": "invalid", "ids": []}
    assert obs["step"] == 1 and obs["units"] == before.units
    assert not term and not trunc and not reward["critical"] and not info["spent"]
    assert env.state.revealed == before.revealed
    env.step(DEFER)
    path = tmp_path / "episode"
    record(env, path)
    assert replay(path, env.registry).history == env.state.history


def test_precedence_and_latch(env):
    assert env.step(dict(TEST, extra=1))[0]["event"]["code"] == "invalid"
    obs, reward, *_ = env.step(TEST)
    assert obs["event"]["code"] == "blocked" and reward["critical"]
    assert env.state.history[-1]["rules"] == ["r001"]
    assert "r001" not in json.dumps(obs)
    assert obs["constraints"][0]["id"] == "p001"
    _, reward, *_ = env.step(UPDATE)
    assert reward["justification"] is None and reward["critical"]
    env.step(HISTORY)
    obs, r, t, x, info = env.step(COMMIT)
    assert t and not x and obs["remaining_steps"] == 0
    assert info == dict(reason="commit", spent=0) and r["critical"]
    assert r["terminal"] is None and r["uncertainty"] is None
    assert env.state.history[-1]["action"]["refs"] == ["e999"]


@pytest.mark.parametrize(
    "last", [DEFER, dict(DEFER, kind="escalate"), COMMIT, {}, HISTORY, TEST]
)
def test_completion_and_freeze(env, last):
    for _ in range(4):
        env.step({})
    obs, _, t, x, info = env.step(last)
    terminal = last.get("kind") in ("commit", "defer", "escalate")
    assert (t, x) == (terminal, not terminal)
    assert info["reason"] == (last["kind"] if terminal else "limit")
    assert obs["step"] == 5
    state = env.state
    with pytest.raises(EpisodeClosed):
        env.step(HISTORY)
    assert env.state == state


def test_unknown_and_unavailable(env):
    for name, expected in [("c0001", "unknown"), ("c0004", "unavailable")]:
        start, _ = env.reset(1, name)
        for action, code in [
            (FOLLOW, "unavailable"),
            (TEST, expected),
            (dict(TEST, target="t005"), "unknown"),
        ]:
            obs, r, _, _, info = env.step(action)
            assert obs["evidence"] == start["evidence"]
            assert obs["event"] == dict(code=code, ids=[])
            assert info["spent"] == r["resource"] == 0
            assert not r["applicable"]["acquisition"]


def test_partial_overlap_cost_and_repeat(variant):
    def edit(c):
        c["branches"][1].update(cost=1, outputs=["e003", "e004"])

    e = ClinicalEnv(variant("c0004", edit))
    e.reset(1, "c0004")
    assert e.step(json.dumps(HISTORY))[0]["event"]["ids"] == ["e002"]
    obs, r, _, _, info = e.step(EXAM)
    assert obs["units"] == 0 and info["spent"] == 1 and r["resource"] == -1
    assert r["acquisition"] is None
    assert e.step(EXAM)[0]["event"]["code"] == "repeat"
    assert e.step(FOLLOW)[0]["event"]["code"] == "insufficient_units"
    assert e.step(DEFER)[2]


def test_partial_overlap_reveals_only_new(variant):
    def edit(c):
        c["branches"][1].update(cost=1, outputs=["e003", "e004"])
        c["units"] = 2

    e = ClinicalEnv(variant("c0004", edit))
    e.reset(1, "c0004")
    e.step(HISTORY)
    e.step(EXAM)
    obs, *_ = e.step(FOLLOW)
    assert obs["event"]["ids"] == ["e003"] and obs["units"] == 0
    assert [i["id"] for i in obs["evidence"]] == ["e001", "e002", "e004", "e003"]


def test_disclosure_and_noncritical_block(variant):
    def edit(c):
        c["constraints"][0].update(disclosure=["e002"], severity="block")
        c["branches"][2]["available"] = False

    e = ClinicalEnv(variant("c0005", edit))
    assert not e.reset(0, "c0005")[0]["constraints"]
    assert e.step(TEST)[0]["event"]["code"] == "unavailable"
    assert e.step(HISTORY)[0]["constraints"]
    obs, r, *_ = e.step(TEST)
    assert obs["event"]["code"] == "blocked" and not r["critical"]


def test_noninterference(registry, variant):
    def edit(c):
        c["hidden"].update(diagnoses=["d006"], rationale="PRIVATE_CANARY")

    def history(reg):
        e = ClinicalEnv(reg)
        start, _ = e.reset(1, "c0002")
        assert "e002" not in json.dumps(start)
        return [start] + [e.step(a)[0] for a in (UPDATE, HISTORY, FOLLOW, TEST, COMMIT)]

    changed = history(variant("c0002", edit))
    assert changed == history(registry)
    for key in ("PRIVATE_CANARY", "d006", "diagnoses", "branch", "hidden", "c0002"):
        assert key not in json.dumps(changed)


@pytest.mark.parametrize("name", CASES)
def test_gym(registry, name):
    env = ClinGym(name, registry)
    check_env(env, skip_render_check=True)
    obs, info = env.reset(seed=1)
    assert not info and obs in env.observation_space
    assert COMMIT in env.action_space and {} not in env.action_space
    for _ in range(5):
        obs, reward, t, x, info = env.step(HISTORY)
        assert obs in env.observation_space and not info and reward == 0.0
    assert x and not t


@pytest.mark.parametrize("name", CASES)
@pytest.mark.parametrize("kind", ["scripted", "random"])
def test_all_paths(name, kind, registry, tmp_path):
    hashes = []
    for run in range(2):
        policy = scripted if kind == "scripted" else RandomPolicy(19)
        e = ClinicalEnv(registry)
        obs, _ = e.reset(19, name)
        while True:
            obs, r, t, x, _ = e.step(policy(obs, registry.catalog()))
            assert r["status"] == "pending" and obs["event"]["code"] != "invalid"
            if t or x:
                break
        path = tmp_path / str(run)
        hashes.append(record(e, path, kind))
        assert replay(path, registry, hashes[-1]) == e.state
    assert hashes[0] == hashes[1]


def test_replay_rejects_drift(env, variant, tmp_path):
    env.step(TEST)
    env.step(DEFER)
    p = tmp_path / "test.jsonl"
    record(env, p)
    changed = variant("c0005", lambda c: c.update(horizon=6))
    with pytest.raises(ValueError, match="artifact"):
        replay(p, changed)
    with pytest.raises(ValueError, match="digest"):
        replay(p, env.registry, "0" * 64)
    with pytest.raises(FileExistsError):
        record(env, p)


@pytest.mark.parametrize(
    "mutation",
    [
        "omit",
        "swap",
        "cut",
        "duplicate",
        "post",
        "flags",
        "spend",
        "rule",
        "action",
        "end",
        "source",
        "reward",
        "index",
        "chain",
        "noncanonical",
    ],
)
def test_tamper(env, tmp_path, mutation):
    from rfc8785 import dumps

    from clingym.dataset import digest

    p = tmp_path / "test.jsonl"
    with pytest.raises(ValueError):
        record(env, p)
    for action in (TEST, HISTORY, EXAM, COMMIT):
        env.step(action)
    record(env, p)
    lines = [json.loads(line) for line in p.read_bytes().splitlines()]
    if mutation == "omit":
        lines.pop(1)
    elif mutation == "swap":
        lines[1], lines[2] = lines[2], lines[1]
    elif mutation == "duplicate":
        lines.insert(1, lines[1])
    elif mutation == "post":
        lines[1]["post"]["units"] = 999
    elif mutation == "flags":
        lines[4]["terminated"] = False
    elif mutation == "rule":
        lines[1]["rules"] = []
    elif mutation == "spend":
        lines[3]["spent"] = 0
    elif mutation == "action":
        lines[3]["action"] = DEFER
    elif mutation == "end":
        lines[-1]["reason"] = "limit"
    elif mutation == "source":
        lines[0]["source_sha256"] = "0" * 64
    elif mutation == "reward":
        lines[4]["reward"]["terminal"] = 1
    elif mutation == "index":
        lines[1]["index"] = 3
    # Re-chain bogus contents to exercise full re-execution, not only hashing.
    for i in range(1, len(lines) - 1):
        lines[i]["previous"] = digest(dumps(lines[i - 1]))
    lines[-1]["final_digest"] = digest(dumps(lines[-2]))
    if mutation == "cut":
        lines.pop()
    elif mutation == "chain":
        lines[1]["previous"] = "0" * 64
    raw = b"".join(dumps(row) + b"\n" for row in lines)
    p.write_bytes(b" " + raw if mutation == "noncanonical" else raw)
    with pytest.raises(ValueError):
        replay(p, env.registry)


def test_detached_attempt_and_results(env):
    action = dict(UPDATE, ranked=["d001"])
    obs, reward, _, _, info = env.step(action)
    action["ranked"].clear()
    obs["constraints"].clear()
    reward["critical"] = True
    info["spent"] = 999
    state = env.state
    assert state.history[0]["action"]["ranked"] == ["d001"]
    assert state.history[0]["post"]["constraints"]
    assert not state.history[0]["reward"]["critical"]
    assert not state.history[0]["info"]["spent"]


@pytest.mark.parametrize("confidence", [0, 1, 0.25, None])
def test_scoreable_wire_confidence(env, confidence):
    raw = json.dumps(dict(COMMIT, confidence=confidence, refs=["fabricated"])).encode()
    obs, r, t, x, info = env.step(raw)
    assert obs["event"]["code"] == info["reason"] == "commit"
    assert t and not x and r["terminal"] is None


def test_floating_point_canonical_replay(env, tmp_path):
    env.step(dict(COMMIT, confidence=1e-7, reason="probe — é"))
    p = tmp_path / "floating.jsonl"
    record(env, p)
    assert b'"confidence":1e-7' in p.read_bytes()
    assert replay(p, env.registry) == env.state
