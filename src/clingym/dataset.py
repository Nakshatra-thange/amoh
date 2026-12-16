"""Rebuild the engineering split in memory and compare with the frozen file."""

import hashlib
import json
from pathlib import Path

from .schemas import Case, Catalog
from .validation import check_families, require, validate_case

CATALOG_HASH = "fe83aca469e5fa2a319e86d70085b94a803d3b8883710b4346c0e7cc6df01dfc"
SEED = 1729


def digest(data: bytes):
    return hashlib.sha256(data).hexdigest()


def read_json(raw: bytes):
    def object_pairs(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj

    def invalid(_):
        raise ValueError("invalid JSON number")

    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=object_pairs,
        parse_constant=invalid,
        parse_float=invalid,
    )


def assign(families, seed=SEED):
    ranked = sorted(set(families), key=lambda f: digest(f"{seed}:{f}".encode()))
    require(len(ranked) >= 2, "need disjoint families")
    return {f: "held-out" if i == 0 else "development" for i, f in enumerate(ranked)}


def snapshot(root: Path):
    raw = (root / "catalog.json").read_bytes()
    require(digest(raw) == CATALOG_HASH, "catalog drift")
    catalog = Catalog.model_validate(read_json(raw))
    cases = []
    rows = []
    for path in sorted((root / "cases").iterdir()):
        require(path.is_file() and not path.is_symlink(), "unexpected case entry")
        raw = path.read_bytes()
        case = Case.model_validate(read_json(raw))
        require(path.name == case.case_id + ".json", "filename mismatch")
        validate_case(case, catalog)
        cases.append(case)
        rows.append(
            dict(
                case_id=case.case_id,
                family_id=case.family_id,
                version=case.version,
                sha256=digest(raw),
            )
        )
    check_families(cases)
    split = assign(c.family_id for c in cases)
    for row in rows:
        row["split"] = split[row["family_id"]]
    return dict(
        version="1.0.0",
        seed=SEED,
        scope="synthetic-provisional-engineering-only",
        catalog_sha256=CATALOG_HASH,
        cases=rows,
    )


def validate_dataset(root: Path):
    expected = snapshot(root)
    manifest = root / "manifests" / "v1.json"
    require(list(manifest.parent.iterdir()) == [manifest], "unexpected manifest")
    actual = read_json(manifest.read_bytes())
    require(
        json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
        "manifest mismatch",
    )
    return expected
