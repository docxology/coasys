# Coasys Repository Operations Dashboard

Coasys Ops is a local control plane for public Coasys repositories. The
command line and dashboard share a SQLite inventory, and Weave describes
repository configuration, dependencies, and deployment readiness.

![Dashboard overview](docs/images/dashboard.png)

Install uv and use the default Python version in [`.python-version`](.python-version).
The minimum supported Python version is 3.13. Run these commands from the checkout.

```sh
uv sync --locked --extra dev
uv run --no-sync coasys status
uv run --no-sync coasys serve --host 127.0.0.1 --port 5050
```

Open [the local dashboard](http://127.0.0.1:5050). The
[documentation index](docs/README.md) covers the CLI, API, configuration,
operations, and verification. The [software manuscript](docs/manuscript/README.md)
describes the design and its evidence.

Released under the [MIT License](LICENSE).
## Development, tests, and citation

Run the offline test suite with `uv run --no-sync pytest -q` after `uv sync --locked --extra dev`; lint with `uv run --no-sync ruff check .`. CI runs the same checks in `.github/workflows/ci.yml`. Citation metadata is in [`CITATION.cff`](CITATION.cff); version history is in [`CHANGELOG.md`](CHANGELOG.md).
