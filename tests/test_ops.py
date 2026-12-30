from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import make_repo_metadata

from coasys_ops.config import OperationPlaybook, RepoOverride, load_config
from coasys_ops.github_api import GitHubClient
from coasys_ops.gitops import run_command
from coasys_ops.models import CommandResult, RepoSnapshot, now_iso
from coasys_ops.ops import CoasysOps


class FakeGitHub(GitHubClient):
    def __init__(self, repos: list[Any]) -> None:
        self.repos = repos

    def list_org_repos(self, org: str, limit: int | None = None) -> list[Any]:
        return self.repos[:limit] if limit else self.repos

    def latest_workflow_run(
        self, full_name: str, branch: str | None = None
    ) -> dict[str, Any] | None:
        return {"status": "completed", "conclusion": "success"}


def _git(command: list[str], cwd: Path) -> None:
    subprocess.run(
        ["git", *command],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


def test_sync_clones_local_git_repo(app_config, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    remote = tmp_path / "remote-demo"
    remote.mkdir()
    _git(["init", "-b", "main"], remote)
    _git(["config", "user.email", "test@example.com"], remote)
    _git(["config", "user.name", "Test"], remote)
    (remote / "README.md").write_text("# demo\n", encoding="utf-8")
    _git(["add", "README.md"], remote)
    _git(["commit", "-m", "initial"], remote)

    metadata = make_repo_metadata("demo", clone_url=str(remote))
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))

    synced = ops.sync_repos([metadata], clone=True)

    assert synced[0]["name"] == "demo"
    assert synced[0]["exists"] is True
    assert (app_config.workspace.repos_dir / "demo" / "README.md").exists()


def test_sync_uses_shallow_partial_clone_by_default(app_config, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    remote = tmp_path / "remote-shallow"
    remote.mkdir()
    _git(["init", "-b", "main"], remote)
    _git(["config", "user.email", "test@example.com"], remote)
    _git(["config", "user.name", "Test"], remote)
    (remote / "README.md").write_text("# one\n", encoding="utf-8")
    _git(["add", "README.md"], remote)
    _git(["commit", "-m", "one"], remote)
    (remote / "README.md").write_text("# two\n", encoding="utf-8")
    _git(["commit", "-am", "two"], remote)

    metadata = make_repo_metadata("shallow", clone_url=remote.resolve().as_uri())
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))

    ops.sync_repos([metadata], clone=True)

    clone = app_config.workspace.repos_dir / "shallow"
    count = subprocess.run(
        ["git", "rev-list", "--count", "HEAD"],
        cwd=clone,
        text=True,
        capture_output=True,
        check=True,
    )
    assert count.stdout.strip() == "1"


def test_validate_detects_missing_clone(app_config) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.sync_repos([metadata], clone=False)

    result = ops.validate_repo("demo")

    assert result["validation_status"] == "missing"
    assert result["ci_conclusion"] == "success"


def test_summary_and_markdown_report_include_tiers_and_statuses(app_config) -> None:  # type: ignore[no-untyped-def]
    repos = [
        make_repo_metadata("ad4m"),
        make_repo_metadata("matrix-link-language"),
    ]
    ops = CoasysOps(config=app_config, github=FakeGitHub(repos))
    ops.sync_repos(repos, clone=False)
    ops.validate_repo("ad4m")

    summary = ops.summary()
    report = ops.report_markdown()

    assert summary["repo_count"] == 2
    assert summary["tiers"]["core"] == 1
    assert summary["tiers"]["language"] == 1
    assert summary["statuses"]["missing"] == 1
    assert "# Coasys Repository Operations Report" in report
    assert "| core | 1 |" in report
    assert "| missing | 1 |" in report
    assert "## Repository Operating Matrix" in report
    assert (
        "| ad4m | core | missing | pending | missing | blocked | deploy_blocked | 0 | none |"
        in report
    )


def test_operate_fleet_reports_clone_config_validate_and_deploy_readiness(app_config) -> None:  # type: ignore[no-untyped-def]
    repos = [
        make_repo_metadata("ad4m"),
        make_repo_metadata("matrix-link-language"),
    ]
    ops = CoasysOps(config=app_config, github=FakeGitHub(repos))

    result = ops.operate_fleet(clone=False, validate=True, deploy=False)
    summary = ops.summary()

    assert result["repo_count"] == 2
    assert result["validated_count"] == 2
    assert result["deployed_count"] == 0
    assert summary["clone_statuses"]["missing"] == 2
    assert summary["config_statuses"]["pending"] == 2
    assert summary["deploy_statuses"]["deploy_blocked"] == 2
    assert "## Deployment Readiness" in ops.report_markdown()


def test_repo_rows_include_operating_statuses(app_config) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.sync_repos([metadata], clone=False)

    repo = ops.list_repos()[0]

    assert repo["clone_status"] == "missing"
    assert repo["config_status"] == "pending"
    assert repo["deploy_status"] == "deploy_blocked"
    assert repo["deploy_command_count"] == 0
    assert "not cloned" in repo["deploy_reason"]


def test_run_profile_blocks_detected_deploy_without_configured_playbook(app_config) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    (local_path / "Makefile").write_text("deploy:\n\t@echo deploy\n", encoding="utf-8")
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
            validation_status="passed",
        )
    )

    with pytest.raises(ValueError, match="explicit playbook"):
        ops.run_profile("demo", "deploy", dry_run=True)


def test_run_profile_dry_run_uses_configured_playbook_commands(app_config, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    (local_path / "Makefile").write_text("deploy:\n\t@echo detected\n", encoding="utf-8")
    app_config.repos["demo"] = RepoOverride(
        playbooks={
            "deploy": OperationPlaybook(
                commands=["echo configured-deploy"],
                dry_run_commands=["echo dry-run-deploy"],
            )
        }
    )
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
            validation_status="passed",
        )
    )
    seen: list[list[str]] = []

    def fake_run_command(command, cwd, timeout_seconds):  # type: ignore[no-untyped-def]
        seen.append(command)
        return CommandResult(
            command=command,
            cwd=cwd,
            exit_code=0,
            stdout="ok\n",
            stderr="",
            started_at=now_iso(),
            finished_at=now_iso(),
        )

    monkeypatch.setattr("coasys_ops.ops.run_command", fake_run_command)

    run = ops.run_profile("demo", "deploy", dry_run=True)

    assert run["status"] == "dry_run_passed"
    assert run["commands"] == [["echo", "dry-run-deploy"]]
    assert seen == [["echo", "dry-run-deploy"]]
    repo = ops.get_repo("demo")
    assert repo is not None
    assert repo["deploy_status"] == "deploy_ready"


def test_execute_deploy_requires_passing_dry_run(app_config, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    app_config.repos["demo"] = RepoOverride(
        playbooks={
            "deploy": OperationPlaybook(
                commands=["echo deploy"],
                dry_run_commands=["echo dry-run"],
            )
        }
    )
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
            validation_status="passed",
        )
    )

    def fake_run_command(command, cwd, timeout_seconds):  # type: ignore[no-untyped-def]
        return CommandResult(
            command=command,
            cwd=cwd,
            exit_code=0,
            stdout="ok\n",
            stderr="",
            started_at=now_iso(),
            finished_at=now_iso(),
        )

    monkeypatch.setattr("coasys_ops.ops.run_command", fake_run_command)

    with pytest.raises(ValueError, match="passing dry run"):
        ops.run_profile("demo", "deploy", execute=True)

    dry_run = ops.run_profile("demo", "deploy", dry_run=True)
    deploy = ops.run_profile("demo", "deploy", execute=True)

    assert dry_run["status"] == "dry_run_passed"
    assert deploy["status"] == "deploy_executed"
    repo = ops.get_repo("demo")
    assert repo is not None
    assert repo["deploy_status"] == "deploy_executed"


def test_deploy_gate_remains_visible_beyond_global_500_run_window(
    app_config,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    app_config.repos["demo"] = RepoOverride(
        playbooks={
            "deploy": OperationPlaybook(
                commands=["echo deploy"],
                dry_run_commands=["echo dry-run"],
            )
        }
    )
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
            validation_status="passed",
        )
    )

    def fake_run_command(command, cwd, timeout_seconds):  # type: ignore[no-untyped-def]
        return CommandResult(
            command=command,
            cwd=cwd,
            exit_code=0,
            stdout="ok\n",
            stderr="",
            started_at=now_iso(),
            finished_at=now_iso(),
        )

    monkeypatch.setattr("coasys_ops.ops.run_command", fake_run_command)

    dry_run = ops.run_profile("demo", "deploy", dry_run=True)
    assert dry_run["status"] == "dry_run_passed"
    for _ in range(600):
        ops.store.create_run("newer-repo", "profile", "deploy", [["true"]])

    repo = ops.get_repo("demo")
    assert repo is not None
    assert repo["deploy_status"] == "deploy_ready"
    assert repo["deploy_reason"] == "deploy dry run passed; explicit execution is still required"

    deploy = ops.run_profile("demo", "deploy", execute=True)
    assert deploy["status"] == "deploy_executed"


def test_configured_start_dry_run_records_start_status(app_config, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    app_config.repos["demo"] = RepoOverride(
        playbooks={
            "start": OperationPlaybook(
                commands=["npm run start"],
                dry_run_commands=["echo start-ready"],
            )
        }
    )
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
            validation_status="passed",
        )
    )

    def fake_run_command(command, cwd, timeout_seconds):  # type: ignore[no-untyped-def]
        return CommandResult(
            command=command,
            cwd=cwd,
            exit_code=0,
            stdout="ready\n",
            stderr="",
            started_at=now_iso(),
            finished_at=now_iso(),
        )

    monkeypatch.setattr("coasys_ops.ops.run_command", fake_run_command)

    run = ops.run_profile("demo", "start", dry_run=True)

    assert run["status"] == "dry_run_passed"
    repo = ops.get_repo("demo")
    assert repo is not None
    assert repo["start_status"] == "dry_run_passed"
    assert "## Playbook Coverage" in ops.report_markdown()


def test_validation_playbook_respects_automatic_flag(app_config, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    app_config.repos["demo"] = RepoOverride(
        playbooks={
            "validate": OperationPlaybook(
                commands=["echo should-not-run"],
                automatic=False,
            )
        }
    )
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
        )
    )

    def fail_if_called(command, cwd, timeout_seconds):  # type: ignore[no-untyped-def]
        raise AssertionError(command)

    monkeypatch.setattr("coasys_ops.ops.run_command", fail_if_called)

    result = ops.validate_repo("demo")

    assert result["validation_status"] == "passed"


def _validation_fixture(app_config, monkeypatch, override):
    metadata = make_repo_metadata("demo")
    local = app_config.workspace.repos_dir / "demo"
    (local / "checks").mkdir(parents=True)
    (local / "Makefile").write_text("test:\n", encoding="utf-8")
    app_config.repos["demo"] = override
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    calls = []

    def record_command(command, cwd, timeout_seconds):
        calls.append((command, cwd, timeout_seconds))
        return CommandResult(
            command=command,
            cwd=cwd,
            exit_code=1 if "fail" in command else 0,
            stdout="",
            stderr="",
            started_at=now_iso(),
            finished_at=now_iso(),
        )

    monkeypatch.setattr("coasys_ops.ops.run_command", record_command)
    ops.sync_repos([metadata], clone=False)
    return ops, local, calls


@pytest.mark.parametrize("profile", ["validate", "validation", "test"])
def test_automatic_validation_uses_playbook_context(app_config, monkeypatch, profile):
    override = RepoOverride(
        timeout_seconds=20,
        validation_commands=["fixture legacy"],
        playbooks={
            profile: OperationPlaybook(
                commands=['fixture "two words"', "fixture check"],
                automatic=True,
                working_dir="checks",
                timeout_seconds=7,
            ),
            "build": OperationPlaybook(commands=["fixture build"], automatic=True),
        },
    )
    ops, local, calls = _validation_fixture(app_config, monkeypatch, override)
    result = ops.validate_repo("demo")
    assert result["validation_status"] == "passed"
    assert calls == [
        (["fixture", "legacy"], local, 20),
        (["fixture", "two words"], (local / "checks").resolve(), 7),
        (["fixture", "check"], (local / "checks").resolve(), 7),
    ]
    # Detection plus the legacy command and two playbook commands, each stored once.
    assert len(result["commands"]["validation"]) == 4
    assert all(run["status"] == "passed" for run in ops.list_runs())


def test_automatic_validation_loads_two_fleet_playbooks(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")
    (tmp_path / "coasys.yml").write_text(
        """
repos:
  demo:
    timeout_seconds: 30
    playbooks:
      validate:
        automatic: true
        working_dir: checks
        commands: fixture lint
        timeout_seconds: 9
        env_required: [COASYS_FIXTURE_READY]
      test:
        automatic: true
        working_dir: tests
        commands: fixture test
      validation:
        automatic: false
        commands: fixture manual
        env_required: [COASYS_MANUAL_ONLY]
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("COASYS_FIXTURE_READY", "yes")
    monkeypatch.delenv("COASYS_MANUAL_ONLY", raising=False)
    config = load_config(tmp_path)
    ops, local, calls = _validation_fixture(config, monkeypatch, config.override_for("demo"))
    (local / "tests").mkdir()

    result = ops.operate_fleet(clone=False, validate=True)
    assert result["validated_count"] == 1
    assert ops.summary()["statuses"] == {"passed": 1}
    assert calls == [
        (["fixture", "lint"], (local / "checks").resolve(), 9),
        (["fixture", "test"], (local / "tests").resolve(), 30),
    ]
    assert len(ops.list_runs()) == 2


def test_automatic_validation_checks_required_names_before_any_commands(app_config, monkeypatch):
    missing = "COASYS_FIXTURE_REQUIRED"
    monkeypatch.delenv(missing, raising=False)
    override = RepoOverride(
        validation_commands=["fixture legacy"],
        playbooks={
            "validate": OperationPlaybook(
                commands=["fixture check"], automatic=True, env_required=[missing]
            )
        },
    )
    ops, _, calls = _validation_fixture(app_config, monkeypatch, override)
    result = ops.validate_repo("demo", execute_detected=True)
    assert result["validation_status"] == "blocked"
    assert result["last_error"] == f"Missing required environment: {missing}"
    assert not calls
    assert not ops.list_runs()


def test_automatic_validation_keeps_manual_playbooks_separate(app_config, monkeypatch):
    override = RepoOverride(
        playbooks={
            "test": OperationPlaybook(commands=["fixture manual"], automatic=False),
            "validate": OperationPlaybook(commands=["fixture check"], automatic=True),
        }
    )
    ops, _, calls = _validation_fixture(app_config, monkeypatch, override)
    ops.validate_repo("demo", execute_detected=True)
    assert [call[0] for call in calls] == [["make", "test"], ["fixture", "check"]]
    calls.clear()
    override.do_not_run_automatically = True
    ops.validate_repo("demo", execute_detected=True)
    assert not calls


def test_automatic_validation_skips_missing_checkout(app_config, monkeypatch):
    override = RepoOverride(
        playbooks={"validate": OperationPlaybook(commands=["fixture check"], automatic=True)}
    )
    ops, local, calls = _validation_fixture(app_config, monkeypatch, override)
    local.rename(local.with_name("moved"))
    result = ops.validate_repo("demo")
    assert result["validation_status"] == "missing"
    assert not calls
    assert not ops.list_runs()


def test_automatic_validation_stops_after_failure(app_config, monkeypatch):
    override = RepoOverride(
        playbooks={
            "validate": OperationPlaybook(commands=["fixture fail"], automatic=True),
            "test": OperationPlaybook(commands=["fixture later"], automatic=True),
        }
    )
    ops, _, calls = _validation_fixture(app_config, monkeypatch, override)
    result = ops.validate_repo("demo")
    assert result["validation_status"] == "failed"
    assert [call[0] for call in calls] == [["fixture", "fail"]]
    assert ops.list_runs()[0]["status"] == "failed"


def test_automatic_validation_rejects_escaping_directory_before_launch(app_config, monkeypatch):
    override = RepoOverride(
        validation_commands=["fixture legacy"],
        playbooks={
            "validate": OperationPlaybook(
                commands=["fixture check"], automatic=True, working_dir="../outside"
            )
        },
    )
    ops, _, calls = _validation_fixture(app_config, monkeypatch, override)
    with pytest.raises(ValueError, match="working_dir escapes repository"):
        ops.validate_repo("demo")
    assert not calls


def test_run_command_missing_executable_returns_127(tmp_path: Path) -> None:
    result = run_command(["definitely-not-a-binary-xyz"], cwd=tmp_path)

    assert result.exit_code == 127
    assert "No such file" in result.stderr
    assert result.timed_out is False


def test_run_command_handles_non_utf8_output(tmp_path: Path) -> None:
    result = run_command(
        [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'\\xff\\xfe\\x80')"],
        cwd=tmp_path,
    )

    assert result.exit_code == 0
    assert "\ufffd" in result.stdout


def test_run_profile_missing_executable_records_failed_run(app_config) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    app_config.repos["demo"] = RepoOverride(
        playbooks={"start": OperationPlaybook(commands=["definitely-not-a-binary-xyz"])}
    )
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
            validation_status="passed",
        )
    )

    run = ops.run_profile("demo", "start", execute=True)

    assert run["status"] == "failed"
    assert run["finished_at"] is not None
    assert "definitely-not-a-binary-xyz" in run["output_tail"]


def test_run_profile_finishes_run_when_runner_raises_unexpectedly(
    app_config,
    monkeypatch,
) -> None:  # type: ignore[no-untyped-def]
    metadata = make_repo_metadata("demo")
    local_path = app_config.workspace.repos_dir / "demo"
    local_path.mkdir(parents=True)
    app_config.repos["demo"] = RepoOverride(
        playbooks={"start": OperationPlaybook(commands=["echo start"])}
    )
    ops = CoasysOps(config=app_config, github=FakeGitHub([metadata]))
    ops.store.upsert_repo(
        RepoSnapshot(
            metadata=metadata,
            tier="active",
            local_path=local_path,
            exists=True,
            commands={"validation": [], "build": [], "start": [], "deploy": []},
            validation_status="passed",
        )
    )

    def explode(command, cwd, timeout_seconds):  # type: ignore[no-untyped-def]
        raise RuntimeError("runner exploded")

    monkeypatch.setattr("coasys_ops.ops.run_command", explode)

    run = ops.run_profile("demo", "start", execute=True)

    assert run["status"] == "failed"
    assert run["finished_at"] is not None
    assert "runner exploded" in run["output_tail"]
