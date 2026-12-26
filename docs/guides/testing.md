# Testing

Tests live under `tests/` and run with:

```bash
uv run --extra dev pytest -q
```

CI in `.github/workflows/` invokes the test suite. Keep tests deterministic,
offline, and based on real files or crafted temporary fixtures.
