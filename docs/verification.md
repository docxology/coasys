# Verification — coasys

Use uv and the Python version in [the project pin](../.python-version) for a clean checkout.

```bash
uv sync --locked --extra dev
uv run --locked --extra dev ruff check .
uv run --locked --extra dev pytest -q --cov=coasys_ops --cov-branch --cov-report=term-missing
```

| Surface | Verified by |
| --- | --- |
| Tests | `uv run --locked --extra dev pytest -q --cov=coasys_ops --cov-branch --cov-report=term-missing` (includes loopback fixtures) |
| Lint | `uv run --locked --extra dev ruff check .` |
| Manuscript sources | `docs/manuscript/config.yaml` lists `00_abstract.md`, `01_architecture.md`, `02_weave.md`, `03_verification.md`, `99_references.md`; all exist, are non-empty, and contain no unresolved placeholders |
| Documentation | `docs/README.md` index and local links |
| Versioning | development version `2026.12.29` matches `pyproject.toml`, `CITATION.cff`, and `CHANGELOG.md` |
| CI | [CI](../.github/workflows/ci.yml) defines the sync, lint and coverage steps above. Check run evidence for the commit before claiming hosted verification. |
| Manuscript validation | [Manuscript workflow](../.github/workflows/manuscript-validation.yml) defines the local equivalent `python3.12 .github/scripts/check_manuscript.py`. |

## Expected results

Ruff reports no issues, pytest meets the coverage threshold, and the manuscript
check passes. Record the tested revision and the local results separately from
any hosted workflow results.
