"""Load a validated snapshot. Only return detached models to callers."""

from pathlib import Path

from ..dataset import CATALOG_HASH, digest, read_json, validate_dataset
from ..schemas import Case, Catalog
from ..validation import require


class Registry:
    def __init__(self, root=Path("data")):
        root = Path(root)
        self._manifest = (root / "manifests/v1.json").read_bytes()
        expected = validate_dataset(root)
        require(read_json(self._manifest) == expected, "manifest changed")
        self._catalog = (root / "catalog.json").read_bytes()
        require(digest(self._catalog) == CATALOG_HASH, "catalog changed")
        self._cases = {}
        for row in expected["cases"]:
            name = row["case_id"]
            raw = (root / "cases" / f"{name}.json").read_bytes()
            require(digest(raw) == row["sha256"], "case changed")
            self._cases[name] = raw

    def case(self, name):
        require(type(name) is str and name in self._cases, "unknown case")
        return Case.model_validate(read_json(self._cases[name]))

    def catalog(self):
        return Catalog.model_validate(read_json(self._catalog))

    def hashes(self, name):
        return dict(
            manifest=digest(self._manifest),
            case=digest(self._cases[name]),
            catalog=digest(self._catalog),
        )
