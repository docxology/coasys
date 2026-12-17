# Coasys Ops Documentation

This directory is the operator and maintainer documentation for the local-first
Coasys repository operations dashboard.

## The dashboard

The control plane after `uv run coasys serve` — fleet overview, per-repo status,
run history, and topology:

![Dashboard overview](images/dashboard.png)

## The Weave language (visual)

Weave is the configuration / design / deployment language for the fleet — a
backward-compatible superset of `coasys.yml`. The dashboard's **Weave** tab is
its visual surface.

**Topology** — the dependency/deploy graph is the visual backbone (tier-coloured
nodes, priority targets, validity check):

![Weave dependency graph](images/weave-graph.png)

**Onboard** — register a new AD4M app and inspect the proposed scaffold command:

![Weave onboard tab](images/weave-onboard.png)

**Deploy** — wave-by-wave rollout order with per-repo gate state and the exact
reason each repo is blocked:

![Weave deploy readiness](images/weave-deploy.png)

Start here by goal:

| Goal | Document |
| --- | --- |
| Understand the system shape | [Architecture](ARCHITECTURE.md) |
| Run fleet commands safely | [CLI Reference](CLI.md) |
| Call the local dashboard API | [Fleet HTTP reference](API.md) and [API surfaces](api/README.md) |
| Configure repositories and playbooks | [Configuration](CONFIGURATION.md) |
| Author the fleet as a visual + textual language | [Weave Language](WEAVE_LANGUAGE.md) |
| Read the formal grammar + lifecycle semantics | [Weave Grammar](WEAVE_GRAMMAR.md) |
| Promote detected commands into safe operations | [Playbooks](PLAYBOOKS.md) |
| Interpret SQLite state, logs, and reports | [State and Reporting](STATE_AND_REPORTING.md) |
| Navigate and smoke-test the web UI | [Dashboard](DASHBOARD.md) |
| Operate the current local fleet | [Operations Runbook](OPERATIONS.md) |
| Prepare a handoff release | [Release Checklist](RELEASE_CHECKLIST.md) |
| Diagnose common failures | [Troubleshooting](TROUBLESHOOTING.md) |

The project is intentionally local-first. Generated clones, logs, SQLite state,
and reports live under `workspace/`, which is ignored by git. Secrets are never
stored in tracked files.

## Start locally

From the checkout with Python 3.13 or later and uv:

```sh
uv sync --locked --extra dev
uv run --no-sync coasys status
uv run --no-sync coasys serve --host 127.0.0.1 --port 5050
```

An empty checkout has no fleet inventory yet. The [operations runbook](OPERATIONS.md)
covers the explicit steps that populate and refresh it. See the
[archive index](archive/README.md) for the recorded release
workspace and the [release checklist](RELEASE_CHECKLIST.md) for its gate.

## Maintainer references

- [Dashboard screenshots](images/README.md)
- [Software manuscript](manuscript/README.md) and [rendering instructions](MANUSCRIPT_RENDER.md)
- [Backlog and shipped scope](BACKLOG.md)
- [Agent guidance](AGENTS.md)
