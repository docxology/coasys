# API Reference

The API is served by FastAPI through:

```bash
uv run coasys serve --host 127.0.0.1 --port 5050
```

The local dashboard has no authentication layer. Keep it bound to
`127.0.0.1`. See the [API surfaces index](api/README.md) for Weave routes
and internal Python interfaces.

## Browser security

Mutating requests (`POST`, `PUT`, `PATCH`, `DELETE`) are rejected with HTTP
`403` when their `Origin` or `Referer` does not match the request `Host`, or
when `Host` is not a loopback host (`127.0.0.1`, `localhost`, or `::1`) or an
explicitly configured bind host. This blocks both ordinary cross-origin requests
and DNS-rebinding requests whose `Origin` and `Host` both name an attacker
domain.

Every response includes a `Content-Security-Policy` header that restricts
scripts, styles, images, frames, and base URLs to the dashboard origin (with
inline styles allowed).

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/summary` | Fleet counts and derived status totals. |
| `GET` | `/api/repos` | List all repositories. |
| `GET` | `/api/repos/{name}` | Repository detail plus recent runs for that repo. |
| `POST` | `/api/repos/{name}/sync` | Refresh one repository from GitHub and local Git. |
| `POST` | `/api/repos/{name}/validate` | Validate one repository. |
| `POST` | `/api/repos/{name}/run/{profile}` | Run one configured profile. |
| `POST` | `/api/operate` | Run fleet operation flow. |
| `GET` | `/api/runs` | List recent runs. |
| `GET` | `/api/runs/{id}` | Fetch one run record. |
| `GET` | `/api/report` | Return the Markdown operations report. |

## Summary

```bash
curl -fsS http://127.0.0.1:5050/api/summary
```

Representative fields:

```json
{
  "repo_count": 99,
  "cloned_count": 99,
  "dirty_count": 0,
  "behind_count": 0,
  "command_count": 328,
  "tiers": {"core": 8},
  "statuses": {"passed": 95, "warn": 4},
  "config_statuses": {"configured": 12, "detected": 84, "unconfigured": 3},
  "deploy_statuses": {"deploy_blocked": 95, "detected": 4}
}
```

## Repository List

```bash
curl -fsS http://127.0.0.1:5050/api/repos
```

Response shape:

```json
{
  "count": 99,
  "repos": [
    {
      "name": "ad4m",
      "tier": "core",
      "local_path": "workspace/repos/ad4m",
      "clone_status": "cloned",
      "config_status": "configured",
      "validation_status": "passed",
      "start_status": "dry_run_passed",
      "deploy_status": "deploy_blocked",
      "deploy_reason": "no deploy playbook configured",
      "next_action": "monitor"
    }
  ]
}
```

Raw GitHub payloads are removed from public API responses.

## Repository Detail

```bash
curl -fsS http://127.0.0.1:5050/api/repos/ad4m
```

The response contains:

- `repo`: decorated repository state.
- `runs`: recent run records for the repository.

Unknown repositories return `404`.

## Sync and Validate

```bash
curl -X POST http://127.0.0.1:5050/api/repos/ad4m/sync
curl -X POST 'http://127.0.0.1:5050/api/repos/ad4m/validate?execute_detected=false'
```

Validation with `execute_detected=true` can run detected commands beyond
automatic checks. Use it intentionally. Unknown repositories return `404`.

## Run Profile

```bash
curl -X POST 'http://127.0.0.1:5050/api/repos/ad4m/run/start?dry_run=true'
curl -X POST 'http://127.0.0.1:5050/api/repos/paperclip/run/deploy?dry_run=true'
```

Parameters:

| Parameter | Type | Meaning |
| --- | --- | --- |
| `dry_run` | boolean | Run readiness commands for the configured playbook. |
| `execute` | boolean | Run configured commands. Mutually exclusive with `dry_run`. |

Unknown repositories return `404`, matching the other per-repository actions.
Invalid profile requests return `400`, including:

- gated profile without explicit playbook,
- missing cloned checkout,
- missing required environment for execution,
- deploy execution without a passing dry run.

## Operate

```bash
curl -X POST 'http://127.0.0.1:5050/api/operate?clone=true&validate=true&tier=core'
curl -X POST 'http://127.0.0.1:5050/api/operate?execute_configured=true&tier=core'
```

Use `deploy=true` only for deploy dry-run readiness. Real deploy execution
requires `execute_deploy=true`, explicit playbooks, required environment, and
operator approval.

## Runs

```bash
curl -fsS 'http://127.0.0.1:5050/api/runs?limit=50'
curl -fsS http://127.0.0.1:5050/api/runs/1
```

Run records include:

- `id`
- `repo_name`
- `kind`
- `profile`
- `status`
- `exit_code`
- timestamps
- command argv list
- output tail
- log path

## Report

```bash
curl -fsS http://127.0.0.1:5050/api/report
```

The response is Markdown with media type `text/markdown`.

