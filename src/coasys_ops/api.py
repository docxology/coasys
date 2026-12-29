from __future__ import annotations

import ipaddress
from collections.abc import Iterable
from pathlib import Path
from typing import Annotated
from urllib.parse import urlparse, urlsplit

from fastapi import Body, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__
from .ops import CoasysOps, RepoNotFoundError
from .weave.deploy import deploy_readiness as weave_deploy_readiness
from .weave.export import json_schema as weave_json_schema
from .weave.export import operation_plan as weave_operation_plan
from .weave.graph import build_graph as weave_build_graph
from .weave.graph import to_mermaid as weave_to_mermaid
from .weave.loader import document_to_mapping, load_document, parse_document
from .weave.scaffold import register_app as weave_register_app
from .weave.seed import render_seed as weave_render_seed
from .weave.validate import validate_document as weave_validate
from .weave.writer import current_file_hash as weave_current_hash
from .weave.writer import save_document as weave_save_document

STATIC_DIR = Path(__file__).parent / "static"
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
_CONTENT_SECURITY_POLICY = (
    "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
    "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
)


def _hostname_from_header(value: str) -> str | None:
    value = value.strip()
    if not value or any(character in value for character in "/?#@\\"):
        return None
    try:
        parsed = urlsplit(f"//{value}")
    except ValueError:
        return None
    if parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
        return None
    return parsed.hostname.rstrip(".") if parsed.hostname else None


def _host_allowed(request: Request, allowed_hosts: frozenset[str]) -> bool:
    hostname = _hostname_from_header(request.headers.get("host", ""))
    if hostname is None:
        return False
    if hostname == "localhost" or hostname in allowed_hosts:
        return True
    try:
        return ipaddress.ip_address(hostname).is_loopback
    except ValueError:
        return False


def _same_origin(request: Request) -> bool:
    """Reject browser requests whose Origin/Referer names another site."""
    host = request.headers.get("host", "")
    for header in ("origin", "referer"):
        value = request.headers.get(header)
        if value and urlparse(value).netloc != host:
            return False
    return True


def _public_repo(repo: dict[str, object]) -> dict[str, object]:
    public = dict(repo)
    public.pop("raw", None)
    return public


def create_app(
    root: Path | None = None,
    *,
    allowed_hosts: Iterable[str] | None = None,
) -> FastAPI:
    ops = CoasysOps(root=root)
    app = FastAPI(title="Coasys Ops Dashboard", version=__version__)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    configured_hosts = frozenset(
        host.strip().lower().strip("[]") for host in allowed_hosts or () if host.strip()
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        if request.method not in _SAFE_METHODS and (
            not _host_allowed(request, configured_hosts) or not _same_origin(request)
        ):
            response: Response = JSONResponse(
                status_code=403,
                content={"detail": "Cross-origin or untrusted Host request rejected"},
            )
        else:
            response = await call_next(request)
        response.headers.setdefault("Content-Security-Policy", _CONTENT_SECURITY_POLICY)
        return response

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> Response:
        return Response(status_code=204)

    @app.get("/api/repos")
    def list_repos() -> dict[str, object]:
        repos = [_public_repo(repo) for repo in ops.list_repos()]
        return {"count": len(repos), "repos": repos}

    @app.get("/api/summary")
    def summary() -> dict[str, object]:
        return ops.summary()

    @app.get("/api/report")
    def report() -> PlainTextResponse:
        return PlainTextResponse(
            ops.report_markdown(),
            media_type="text/markdown; charset=utf-8",
        )

    @app.post("/api/operate")
    def operate(
        clone: bool = True,
        validate: bool = True,
        deploy: bool = False,
        execute_deploy: bool = False,
        execute_configured: bool = False,
        tier: str | None = None,
        limit: int | None = None,
    ) -> dict[str, object]:
        return ops.operate_fleet(
            clone=clone,
            validate=validate,
            deploy=deploy,
            execute_deploy=execute_deploy,
            execute_configured=execute_configured,
            tier=tier,
            limit=limit,
        )

    @app.get("/api/repos/{name}")
    def get_repo(name: str) -> dict[str, object]:
        repo = ops.get_repo(name)
        if repo is None:
            raise HTTPException(status_code=404, detail=f"Repository {name!r} not found")
        runs = [run for run in ops.list_runs(limit=200) if run["repo_name"] == name]
        return {"repo": _public_repo(repo), "runs": runs}

    @app.post("/api/repos/{name}/sync")
    def sync_repo(name: str) -> dict[str, object]:
        try:
            repo = ops.sync_repo(name)
        except RepoNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"repo": _public_repo(repo)}

    @app.post("/api/repos/{name}/validate")
    def validate_repo(name: str, execute_detected: bool = False) -> dict[str, object]:
        try:
            repo = ops.validate_repo(name, execute_detected=execute_detected)
        except RepoNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"repo": _public_repo(repo)}

    @app.post("/api/repos/{name}/run/{profile}")
    def run_profile(
        name: str,
        profile: str,
        dry_run: bool = False,
        execute: bool = False,
    ) -> dict[str, object]:
        try:
            return {"run": ops.run_profile(name, profile, dry_run=dry_run, execute=execute)}
        except RepoNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/runs")
    def list_runs(limit: int = 100) -> dict[str, object]:
        runs = ops.list_runs(limit=limit)
        return {"count": len(runs), "runs": runs}

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: int) -> dict[str, object]:
        run = ops.get_run(run_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        return {"run": run}

    # ----------------------------------------------------------------- Weave
    weave_root = root or Path.cwd()

    @app.get("/api/weave/document")
    def weave_document() -> dict[str, object]:
        document = load_document(weave_root)
        issues = weave_validate(document)
        return {
            "document": document_to_mapping(document),
            "issues": [issue.to_dict() for issue in issues],
            "targets": document.targets(),
            "hash": weave_current_hash(weave_root),
        }

    @app.post("/api/weave/document")
    def weave_save(
        payload: Annotated[dict, Body()] = None,
        base_hash: Annotated[str | None, Header(alias="X-Weave-Base-Hash")] = None,
    ) -> dict[str, object]:
        """Validate-gated save-back. Writes only when there are no errors.

        Optimistic concurrency: when the client sends the hash it loaded, refuse
        the save if the file changed on disk underneath it (e.g. a hand edit).
        """
        payload = payload or {}
        if base_hash is not None:
            current = weave_current_hash(weave_root)
            if current is not None and current != base_hash:
                return {"ok": False, "saved": False, "conflict": True,
                        "current_hash": current, "issues": []}
        try:
            document = parse_document(payload)
        except Exception as exc:  # noqa: BLE001 - surface parse errors to the editor
            return {"ok": False, "saved": False, "parse_error": str(exc), "issues": []}
        issues = weave_validate(document)
        issue_dicts = [issue.to_dict() for issue in issues]
        if any(i.level == "error" for i in issues):
            return {"ok": False, "saved": False, "issues": issue_dicts}
        path = weave_save_document(document, root=weave_root)
        return {"ok": True, "saved": True, "issues": issue_dicts, "path": str(path),
                "hash": weave_current_hash(weave_root)}

    @app.get("/api/weave/starters")
    def weave_starters() -> dict[str, object]:
        document = load_document(weave_root)
        return {
            "starters": {k: v.model_dump(exclude_none=True) for k, v in document.starters.items()},
        }

    @app.post("/api/weave/create-app")
    def weave_create_app(
        payload: Annotated[dict, Body()] = None,
        base_hash: Annotated[str | None, Header(alias="X-Weave-Base-Hash")] = None,
    ) -> dict[str, object]:
        """Scaffold + register a new AD4M app (validate-gated save).

        Optimistic concurrency: when the client sends the hash it loaded,
        refuse the save if the file changed on disk underneath it.
        """
        payload = payload or {}
        if base_hash is not None:
            current = weave_current_hash(weave_root)
            if current is not None and current != base_hash:
                return {"ok": False, "saved": False, "conflict": True,
                        "current_hash": current, "issues": []}
        name = (payload.get("name") or "").strip()
        if not name:
            raise HTTPException(status_code=400, detail="missing 'name'")
        document = load_document(weave_root)
        try:
            new_doc, command = weave_register_app(
                document,
                name,
                starter_key=payload.get("starter", "ad4m"),
                template=payload.get("template"),
                route=payload.get("route"),
                port=payload.get("port"),
            )
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        issues = weave_validate(new_doc)
        issue_dicts = [i.to_dict() for i in issues]
        if any(i.level == "error" for i in issues):
            return {"ok": False, "saved": False, "command": command, "issues": issue_dicts}
        path = weave_save_document(new_doc, root=weave_root)
        return {
            "ok": True,
            "saved": True,
            "command": command,
            "repo": name,
            "issues": issue_dicts,
            "path": str(path),
            "hash": weave_current_hash(weave_root),
        }

    @app.get("/api/weave/schema")
    def weave_schema() -> dict[str, object]:
        return weave_json_schema()

    @app.get("/api/weave/graph")
    def weave_graph() -> dict[str, object]:
        return weave_build_graph(load_document(weave_root)).to_dict()

    @app.get("/api/weave/graph.mmd")
    def weave_graph_mermaid() -> PlainTextResponse:
        return PlainTextResponse(weave_to_mermaid(load_document(weave_root)))

    @app.get("/api/weave/plan")
    def weave_plan(profile: str = "build") -> dict[str, object]:
        return weave_operation_plan(load_document(weave_root), profile)

    @app.get("/api/weave/deploy-check")
    def weave_deploy_check(environment: str | None = None) -> dict[str, object]:
        return weave_deploy_readiness(load_document(weave_root), environment=environment)

    @app.get("/api/weave/seed/{name}")
    def weave_seed(name: str) -> dict[str, object]:
        try:
            return weave_render_seed(load_document(weave_root), name)
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/weave/validate")
    def weave_validate_payload(payload: Annotated[dict, Body()] = None) -> dict[str, object]:
        payload = payload or {}
        try:
            document = parse_document(payload)
        except Exception as exc:  # noqa: BLE001 - surface parse errors to the editor
            return {"ok": False, "parse_error": str(exc), "issues": []}
        issues = weave_validate(document)
        return {
            "ok": not any(i.level == "error" for i in issues),
            "issues": [issue.to_dict() for issue in issues],
        }

    return app
