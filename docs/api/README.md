# Local API surfaces

Coasys Ops serves a loopback dashboard through [the FastAPI app factory](../../src/coasys_ops/api.py).
Start with the [fleet HTTP reference](../API.md) for routes, response examples,
and operator actions. The [CLI reference](../CLI.md) documents the separate
terminal interface. Keep the dashboard on loopback. The application supplies
no authentication layer.

## Weave HTTP routes

The dashboard uses [these route handlers](../../src/coasys_ops/api.py) to read,
validate, and save the local configuration. See [the language guide](../WEAVE_LANGUAGE.md)
for the configuration model.

Mutating HTTP requests require a loopback (`127.0.0.1`, `localhost`, `::1`) or
explicitly allowed `Host` and matching `Origin`/`Referer`; otherwise they return
HTTP 403. Responses carry the dashboard `Content-Security-Policy`; see
[browser security](../API.md#browser-security).

| Route | Contract |
| --- | --- |
| `GET /api/weave/document` | Returns the local document mapping, validation issues, targets, and current file hash. |
| `POST /api/weave/validate` | Parses the supplied document and returns `ok` and `issues`. A parse failure includes `parse_error`. This route does not save. |
| `POST /api/weave/document` | Validates before saving. Read the `ok` and `saved` fields for the outcome. With `X-Weave-Base-Hash`, a changed on-disk hash returns `conflict` and `current_hash` without saving. The conflict is reported in the response body. |
| `GET /api/weave/starters` | Returns the configured starter definitions keyed by name. |
| `POST /api/weave/create-app` | Validates and saves a local app registration and returns the proposed scaffold command as text. The HTTP handler does not run it. A missing name or invalid starter request returns HTTP 400. With `X-Weave-Base-Hash`, a changed on-disk hash returns `conflict` and `current_hash` without saving. |
| `GET /api/weave/schema` | Returns the Weave document JSON Schema. |
| `GET /api/weave/graph` | Returns the dependency graph as JSON. |
| `GET /api/weave/graph.mmd` | Returns the dependency graph as Mermaid text. |
| `GET /api/weave/plan` | Returns the configured operation plan. The `profile` query defaults to `build`. |
| `GET /api/weave/deploy-check` | Reports deployment readiness for the optional `environment` query. The endpoint does not deploy. |
| `GET /api/weave/seed/{name}` | Returns a rendered seed definition. Invalid names return HTTP 404. |

## Internal Python boundaries

| Component | Responsibility |
| --- | --- |
| [`api.create_app(root)`](../../src/coasys_ops/api.py) | Constructs the ASGI app used by the `serve` command and by local fixture tests. |
| [`CoasysOps`](../../src/coasys_ops/ops.py) | Coordinates inventory, run records, repository operations, and report generation. |
| [SQLite store](../../src/coasys_ops/store.py) | Persists and reads local repository and run state. See [state and reporting](../STATE_AND_REPORTING.md). |
| [Weave loader](../../src/coasys_ops/weave/loader.py), [validator](../../src/coasys_ops/weave/validate.py), and [writer](../../src/coasys_ops/weave/writer.py) | Parse document mappings, report semantic issues, and persist an accepted local configuration. |
| [Weave graph](../../src/coasys_ops/weave/graph.py) and [export](../../src/coasys_ops/weave/export.py) | Supply the derived graph, schema, and plan to local callers. |
| [GitHub client](../../src/coasys_ops/github_api.py) | Accesses GitHub as an outbound dependency of the operator. |

The Python components are implementation boundaries for the local CLI and
dashboard. See [architecture](../ARCHITECTURE.md) for their coordination and
[the API fixture tests](../../tests/test_api.py) for exercised response behavior.
