# Testing

Tests live under `tests/` and run with:

```bash
uv run --locked --extra dev pytest -q
```

Use the [local verification commands](../verification.md) for lint, coverage and
manuscript checks. Hosted runs depend on repository and workflow permissions.
Keep tests deterministic, offline, and based on real files or crafted temporary
fixtures.
