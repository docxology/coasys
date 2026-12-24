from __future__ import annotations

from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "src" / "coasys_ops" / "static"


def test_static_assets_escape_untrusted_values() -> None:
    escape_js = (STATIC / "escape.js").read_text(encoding="utf-8")
    assert "export function escapeHtml" in escape_js
    assert "&lt;" in escape_js and "&quot;" in escape_js

    app_js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert 'from "./escape.js"' in app_js
    assert "${repo.name}" not in app_js
    assert "${repo.description" not in app_js
    assert "${repo.deploy_reason" not in app_js

    weave_js = (STATIC / "weave.js").read_text(encoding="utf-8")
    assert 'from "./escape.js"' in weave_js
    assert "${issue.message}" not in weave_js
    assert "${repo.description" not in weave_js
