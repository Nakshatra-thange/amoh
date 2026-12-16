import json
import shutil
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

from clingym.dataset import assign, read_json, snapshot, validate_dataset
from clingym.schemas import Case, Catalog
from clingym.validation import check_families, public_initial, validate_case

DATA = Path(__file__).resolve().parents[1] / "data"
CATALOG = Catalog.model_validate(read_json((DATA / "catalog.json").read_bytes()))


def fixture(n=2):
    return read_json((DATA / f"cases/c{n:04}.json").read_bytes())


def admit(data):
    case = Case.model_validate(data)
    validate_case(case, CATALOG)
    return case


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("case_id", "c0001-answer"),
        ("family_id", "f003"),
        ("version", ""),
        ("units", True),
        ("units", -1),
        ("horizon", 0),
        ("units", "1"),
        ("population", "child"),
        ("initial", ["e099"]),
        ("initial", ["e001", "e001"]),
        ("evidence.1.fact", "nasal"),
        ("evidence.1.id", "e001"),
        ("evidence.1.finding", "unknown"),
        ("evidence.1.text", " "),
        ("hidden.diagnoses", ["d999"]),
        ("hidden.diagnoses", []),
        ("hidden.allowed", ["defer"]),
        ("hidden.readiness", [["e999"]]),
        ("hidden.allowed", ["prescribe"]),
        ("branches.0.kind", "request_test"),
        ("branches.0.target", "t099"),
        ("branches.0.requires", ["e003"]),
        ("branches.0.requires", ["e999"]),
        ("branches.0.outputs", ["e999"]),
        ("branches.0.outputs", []),
        ("branches.0.available", False),
        ("branches.0.cost", -1),
        ("branches.0.cost", 3),
        ("branches.0.cost", False),
        ("branches.0.assumptions", " "),
        ("branches.0.source", "s9999"),
        ("branches.0.provenance", "observed"),
        ("branches.0.provenance", "evidence-backed"),
        ("branches.2.outputs", ["e002"]),
        ("branches.2.source", "s0012"),
        ("branches.2.cost", 1),
        ("source.origin", "observed"),
        ("source.license", "unverified"),
        ("source.permissions", ["local-validation", "training"]),
        ("source.permissions", []),
        ("review.status", "reviewed"),
        ("review.reviewers", ["unverified"]),
        ("initial_answer", "d001"),
        ("evidence.0.text", "Adult outpatient reports D-0-0-1."),
        ("evidence.0.text", "Adult outpatient reports ALLERGIC rhinitis."),
        ("evidence.0.text", "Adult outpatient reports HIDDEN_ANSWER_CANARY."),
        ("evidence.2.text", "c0002"),
    ],
)
def test_bad_input(path, value):
    data = fixture()
    node = data
    *keys, last = path.split(".")
    for k in keys:
        node = node[int(k) if k.isdigit() else k]
    node[last] = value
    with pytest.raises(ValueError):
        admit(data)


@pytest.mark.parametrize(
    "field", ["review", "source", "initial", "hidden", "constraints"]
)
def test_missing(field):
    data = fixture()
    del data[field]
    with pytest.raises(ValueError):
        admit(data)


@pytest.mark.parametrize("raw", [b'{"a":1,"a":2}', b'{"x":NaN}', b'{"x":1e999}'])
def test_wire(raw):
    with pytest.raises(ValueError):
        read_json(raw)


def test_conflicting_branches():
    data = fixture()
    data["branches"].append(dict(data["branches"][0], outputs=["e003"]))
    with pytest.raises(ValueError, match="duplicate"):
        admit(data)


@pytest.mark.parametrize(
    "change",
    [
        dict(target="t001"),
        dict(required=["e001"], forbidden=["e001"]),
        dict(disclosure=["e999"]),
        dict(text="answer canary"),
        dict(diagnosis="d001"),
        dict(forbidden=["e001"]),
    ],
)
def test_rule(change):
    data = fixture(5)
    data["constraints"][0].update(change)
    with pytest.raises(ValueError):
        admit(data)


def test_overlapping_rules():
    data = fixture(5)
    data["constraints"].append(
        dict(data["constraints"][0], id="r002", severity="block")
    )
    with pytest.raises(ValueError, match="overlapping"):
        admit(data)


def test_disclosure():
    data = fixture(5)
    assert public_initial(admit(data))["constraints"]
    data["constraints"][0]["disclosure"] = ["e002"]
    assert not public_initial(admit(data))["constraints"]


def test_private_key_invariance():
    data = fixture()
    obs = public_initial(admit(data))
    data["hidden"].update(diagnoses=["d006"], rationale="ANSWER_CANARY")
    assert (
        public_initial(admit(data))
        == obs
        == dict(
            v=1,
            step=0,
            units=2,
            remaining_steps=5,
            evidence=[dict(id="e001", text=data["evidence"][0]["text"])],
            constraints=[],
            event=dict(code="start", ids=[]),
        )
    )


def test_excluded_sources():
    for details in [
        dict(provenance="observed", prefix=[]),
        dict(provenance="evidence-backed", locator="x", applicability="x"),
    ]:
        data = fixture()
        data["branches"][0].update(details)
        with pytest.raises(ValueError, match="source outside"):
            admit(data)


def test_family_checks():
    data = fixture()
    other = deepcopy(data)
    other.update(case_id="c0999", family_id="f0999")
    with pytest.raises(ValueError, match="duplicate"):
        check_families([admit(data), admit(other)])
    other["evidence"][1]["text"] += " Recently."
    with pytest.raises(ValueError, match="shared source"):
        check_families([admit(data), admit(other)])
    other["source"]["artifact"] = "s0999"
    for b in other["branches"]:
        if b["source"]:
            b["source"] = "s0999"
    with pytest.raises(ValueError, match="near duplicate"):
        check_families([admit(data), admit(other)])
    other["family_id"] = data["family_id"]
    check_families([admit(data), admit(other)])


def test_split_and_hashes():
    rows = validate_dataset(DATA)["cases"]
    assert len(rows) == 5
    ids = [r["family_id"] for r in rows]
    assert assign(ids) == assign(reversed(ids)) == assign(ids + ids)
    dev, held = [
        {r["family_id"] for r in rows if r["split"] == name}
        for name in ("development", "held-out")
    ]
    assert dev and held and dev.isdisjoint(held)
    for row in rows:
        assert set(row) == {"case_id", "family_id", "version", "sha256", "split"}
        raw = (DATA / "cases" / (row["case_id"] + ".json")).read_bytes()
        assert row["sha256"] == sha256(raw).hexdigest()


@pytest.fixture
def root(tmp_path):
    return shutil.copytree(DATA, tmp_path / "data")


@pytest.mark.parametrize("mutation", ["overlap", "hash", "label", "seed", "missing"])
def test_manifest_drift(root, mutation):
    p = root / "manifests/v1.json"
    obj = json.loads(p.read_text())
    rows = obj["cases"]
    if mutation == "overlap":
        held = next(r for r in rows if r["split"] == "held-out")
        held["family_id"] = next(r for r in rows if r["split"] == "development")[
            "family_id"
        ]
    elif mutation == "hash":
        rows[0]["sha256"] = "0" * 64
    elif mutation == "label":
        rows[0]["answer"] = "canary"
    elif mutation == "seed":
        obj["seed"] += 1
    else:
        rows.pop()
    p.write_text(json.dumps(obj))
    with pytest.raises(ValueError, match="manifest mismatch"):
        validate_dataset(root)


def test_changed_bytes(root):
    p = root / "cases/c0001.json"
    p.write_bytes(p.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="manifest mismatch"):
        validate_dataset(root)


def test_catalog_canary(root):
    p = root / "catalog.json"
    catalog = json.loads(p.read_text())
    catalog["diagnoses"]["d001"] = "ANSWER_CANARY"
    p.write_text(json.dumps(catalog))
    with pytest.raises(ValueError, match="catalog drift"):
        snapshot(root)


def test_leaky_filename(root):
    p = root / "cases/c0001.json"
    p.rename(p.with_name("d001.json"))
    with pytest.raises(ValueError, match="filename"):
        snapshot(root)


def test_joint_budget_and_horizon():
    data = fixture(4)
    data["branches"][1]["cost"] = 1
    data["hidden"]["readiness"] = [["e003", "e004"]]
    with pytest.raises(ValueError, match="unreachable readiness"):
        admit(data)
    data["units"] = 2
    admit(data)
    data["horizon"] = 3
    with pytest.raises(ValueError, match="unreachable readiness"):
        admit(data)


def test_constraint_blocks_terminal_key():
    data = fixture(5)
    data["constraints"][0].update(kinds=["commit"], target=None, diagnosis="d004")
    with pytest.raises(ValueError, match="blocked disposition"):
        admit(data)


def test_evidence_states_are_distinct():
    case = admit(fixture(1))
    assert case.hidden.diagnoses is None
    assert [e.finding for e in case.evidence] == ["reported", "missing", "negative"]
    branch = case.branches[-1]
    assert branch.available and branch.provenance == "unknown" and not branch.outputs
    assert not admit(fixture(4)).branches[2].available
