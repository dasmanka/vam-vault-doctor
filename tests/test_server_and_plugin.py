"""End-to-end tests for FastAPI handlers, Pro HTTP 402 gating, plugin install, and C# syntax hygiene."""

from __future__ import annotations

import base64
import json
import time
from pathlib import Path

import pytest
from fastapi import HTTPException
from nacl.signing import SigningKey

from doctor import licensing, server
from doctor.demo_sandbox import create_demo_sandbox
from doctor.plugin_installer import (
    get_plugin_status,
    install_frameguard_plugin,
    uninstall_frameguard_plugin,
)


def _issue_test_vam_key(sk: SigningKey) -> str:
    payload = {"app": "vam", "exp": 0, "iat": int(time.time()), "tier": "vam_pro", "uid": "tester"}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig = sk.sign(raw).signature
    b32p = base64.b32encode(raw).decode("ascii").rstrip("=")
    b32s = base64.b32encode(sig).decode("ascii").rstrip("=")
    return f"VAM-{b32p}.{b32s}"


def test_plugin_install_uninstall_and_csharp_structure(tmp_path: Path) -> None:
    vam_dir = tmp_path / "VaM"
    vam_dir.mkdir()

    st0 = get_plugin_status(vam_dir)
    assert st0["installed"] is False

    st1 = install_frameguard_plugin(vam_dir)
    assert st1["installed"] is True
    assert st1["up_to_date"] is True
    target = Path(st1["target_path"])
    assert target.is_file()

    cs_src = target.read_text(encoding="utf-8")
    assert "public class FrameGuardHUD : MVRScript" in cs_src
    assert cs_src.count("{") == cs_src.count("}")
    assert "Assembly-CSharp" not in cs_src

    st2 = uninstall_frameguard_plugin(vam_dir)
    assert st2["installed"] is False
    assert not target.exists()


def test_server_routes_and_free_vs_pro_api_flow(tmp_path: Path, monkeypatch) -> None:
    settings_file = tmp_path / "settings.json"
    monkeypatch.setenv("VAM_DOCTOR_SETTINGS_PATH", str(settings_file))

    sk = SigningKey.generate()
    pub_b64 = base64.b64encode(bytes(sk.verify_key)).decode("ascii")
    monkeypatch.setattr(licensing, "HUB_ED25519_PUBLIC_KEY_B64", pub_b64)

    # Verify expected FastAPI routes are registered
    route_paths = {getattr(r, "path", "") for r in server.app.routes}
    for required in (
        "/",
        "/api/health",
        "/api/settings",
        "/api/license/activate",
        "/api/demo-sandbox",
        "/api/scan",
        "/api/pro/quarantine",
        "/api/pro/remap-scenes",
        "/api/pro/optimize-vram",
        "/api/rollback",
        "/api/plugin/install",
        "/api/plugin/uninstall",
        "/api/checkout",
    ):
        assert required in route_paths

    health = server.api_health()
    assert health["status"] == "ok"
    assert health["port"] == 17430

    index_resp = server.serve_index()
    html = Path(index_resp.path).read_text(encoding="utf-8")
    assert "VaM Vault Doctor" in html
    assert "cdn." not in html.lower() and "fonts.googleapis.com" not in html.lower()

    sandbox = create_demo_sandbox(tmp_path / "sandbox")["sandbox_dir"]

    # Free Core scan works without Pro key
    scan_data = server.api_scan_library(server.ScanRequest(vam_dir=sandbox))
    assert scan_data["library"]["summary"]["valid_vars"] == 6
    assert scan_data["scenes"]["total_remappable"] == 2
    assert scan_data["vram"]["bloated_var_count"] == 1

    # Pro endpoints reject Free mode with HTTP 402
    with pytest.raises(HTTPException) as exc_q:
        server.api_pro_quarantine(
            server.QuarantineRequest(vam_dir=sandbox, rel_paths=["StudioAlpha.LightRig.1.var"])
        )
    assert exc_q.value.status_code == 402

    with pytest.raises(HTTPException) as exc_r:
        server.api_pro_remap_scenes(server.SceneRemapRequest(vam_dir=sandbox))
    assert exc_r.value.status_code == 402

    with pytest.raises(HTTPException) as exc_v:
        server.api_pro_optimize_vram(
            server.VramOptimizeRequest(vam_dir=sandbox, rel_paths=["StudioBeta.StageProps.5.var"])
        )
    assert exc_v.value.status_code == 402

    # Activate valid VAM Pro key offline
    vam_key = _issue_test_vam_key(sk)
    act = server.api_activate_license(server.LicenseActivateRequest(license_key=vam_key))
    assert act["activated"] is True
    assert act["license"]["is_pro"] is True

    # Now Pro quarantine + rollback succeed
    q_pro = server.api_pro_quarantine(
        server.QuarantineRequest(vam_dir=sandbox, rel_paths=["StudioAlpha.LightRig.1.var"])
    )
    assert len(q_pro["entries"]) == 1

    rb = server.api_rollback(server.RollbackRequest(vam_dir=sandbox, batch_id=q_pro["batch_id"]))
    assert rb["restored_count"] == 1
