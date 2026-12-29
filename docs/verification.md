# Verification — coasys

Run these checks from a clean checkout with Python 3.13+ and uv:

```bash
uv sync --locked --extra dev
uv run --extra dev ruff check .
uv run --extra dev pytest -q --cov=coasys_ops --cov-branch --cov-report=term-missing
```

| Surface | Verified by |
| --- | --- |
| Tests | `uv run --extra dev pytest -q --cov=coasys_ops --cov-branch --cov-report=term-missing` (12 test modules, loopback fixtures) |
| Lint | `uv run --extra dev ruff check .` |
| Manuscript sources | `docs/manuscript/config.yaml` lists `00_abstract.md`, `01_architecture.md`, `02_weave.md`, `03_verification.md`, `99_references.md`; all exist, are non-empty, and contain no unresolved placeholders |
| Documentation | `docs/README.md` index and local links |
| Versioning | development version `2026.12.29` matches `pyproject.toml`, `CITATION.cff`, and `CHANGELOG.md` |
| CI | `.github/workflows/ci.yml` runs sync, ruff, and pytest |

## Expected results

`ruff` reports no issues and the pytest suite passes; the repository then
satisfies the required checks of `docs/repository-standard.md`.
