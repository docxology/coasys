# API index — coasys

Coasys Ops is the Python package `coasys_ops` under `src/coasys_ops/`.
See [README.md](README.md) for the HTTP route contract; the module map below
lists the public surfaces.

| Module | Responsibility |
| --- | --- |
| `coasys_ops.cli` | Typer CLI entry point (`coasys status`, `coasys serve`, fleet operations). |
| `coasys_ops.api` | FastAPI app factory `create_app(root)` serving the dashboard and `/api/*` routes. |
| `coasys_ops.config` | Repository configuration and `coasys.yml` loading/validation. |
| `coasys_ops.detect` | Auto-detection of build/start/deploy commands across project toolchains. |
| `coasys_ops.github_api` | Read-only GitHub metadata access for public repositories. |
| `coasys_ops.gitops` | Local clone, sync, and freshness operations. |
| `coasys_ops.ops` | `CoasysOps` coordinator for inventory, runs, reports, and repository actions. |
| `coasys_ops.store` | SQLite persistence for repository and run state. |
| `coasys_ops.weave` | Weave document parsing, schema validation, dependency graph, and planning. |

## CLI

```bash
uv run --no-sync coasys status
uv run --no-sync coasys serve --host 127.0.0.1 --port 5050
```

The CLI reference lives in [`docs/CLI.md`](../CLI.md) and the HTTP reference in
[`docs/API.md`](../API.md).
