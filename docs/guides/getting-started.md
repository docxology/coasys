# Getting started

Coasys Ops is a local control plane for public Coasys repositories. The command line and dashboard share a SQLite inventory, and Weave describes repository configuration, dependencies, and deployment readiness.

## Run the local checks

```bash
uv run --extra dev pytest -q
```

Inspect [../verification.md](../verification.md) for what each check proves and
[../repository-standard.md](../repository-standard.md) for the repository
contract.
