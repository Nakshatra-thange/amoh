import subprocess
import sys
import tomllib
from importlib.metadata import distribution
from pathlib import Path

import clingym


def test_installed_metadata_matches_project():
    manifest = Path(__file__).parents[1] / "pyproject.toml"
    project = tomllib.loads(manifest.read_text(encoding="utf-8"))["project"]
    dist = distribution(project["name"])
    assert dist.version == clingym.__version__ == project["version"]
    assert dist.metadata["Requires-Python"] == project["requires-python"]
    assert dist.requires == project["dependencies"]


def test_isolated_import_is_quiet(tmp_path):
    result = subprocess.run(
        [sys.executable, "-I", "-c", "import clingym"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        timeout=10,
    )
    assert result.stdout == result.stderr == b""
    assert not list(tmp_path.iterdir())
