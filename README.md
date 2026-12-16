# ClinGym

Phase 1 research specification for sequential adult outpatient diagnostic reasoning.
No simulator, case corpus or clinical use. See the [original proposal](README%20%283%29.md)
and [phase gates](buildphase.md).

- [Research and hypotheses](docs/research.md)
- [Environment contract](docs/architecture.md)
- [Evaluation protocol](docs/eval_protocol.md)
- [Data policy](docs/data_policy.md)
- [Phase 1 audit](docs/audits/phase_1.md)

## Local checks

From the project root with Python 3.11+ and uv 0.9.28, run the following.
The first sync needs access to package distributions. It creates a local
virtual environment and installs the package editable with locked dev tools.

```sh
uv sync --locked --python 3.11
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked python -m pytest -q
uv build
```

Use 3.12 in the sync command for the second CI target. Build outputs go to
`dist/`. No runtime dependencies, credentials or clinical data are required.
