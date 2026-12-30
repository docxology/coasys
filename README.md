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

After `uv sync --locked --extra dev`, run `uv run --no-sync pytest -q` and
`uv run --no-sync ruff check .`. The [verification guide](docs/verification.md)
covers local branch coverage and manuscript checks. Hosted runs depend on
GitHub Actions and the individual workflows being enabled.

See [citation metadata](CITATION.cff) and the [version history](CHANGELOG.md).
