"""Red-Team adversarial regression tests for VaM Vault Doctor hardening (v1.0.1)."""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import zipfile
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from doctor import config, server
from doctor.dependency_remapper import analyze_scene_dependencies, remap_scene_dependencies
from doctor.plugin_installer import get_plugin_target_path
from doctor.quarantine import list_rollback_batches, quarantine_vars, rollback_batch
from doctor.texture_optimizer import optimize_var_textures
from doctor.var_scanner import scan_vam_library


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_var(path: Path, meta_bytes: bytes, extra: dict[str, bytes] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("meta.json", meta_bytes)
        for name, data in (extra or {}).items():
            zf.writestr(name, data)


def _palette_png_with_trns(size: tuple[int, int]) -> bytes:
    buf = io.BytesIO()
    im = Image.new("P", size, 0)
    im.putpalette([0, 0, 0, 220, 40, 40] + [0] * (256 * 3 - 6))
    im.putpixel((0, 0), 1)
    im.save(buf, format="PNG", transparency=0)
    return buf.getvalue()


def test_simplejson_trailing_comma_and_orphan_protection(tmp_path: Path) -> None:
    addons = tmp_path / "AddonPackages"
    (tmp_path / "Saves" / "scene").mkdir(parents=True)
    (tmp_path / "Saves" / "Person" / "appearance").mkdir(parents=True)

    _make_var(
        addons / "CreatorA.TrailingComma.1.var",
        b'\xef\xbb\xbf{"creatorName":"CreatorA","packageName":"TrailingComma","dependencies":{},}',
    )
    _make_var(addons / "Hair/CreatorH.FavHair.1.var", b'{"creatorName":"CreatorH","packageName":"FavHair","dependencies":{}}')
    _make_var(addons / "Looks/CreatorL.FavDress.1.var", b'{"creatorName":"CreatorL","packageName":"FavDress","dependencies":{}}')
    _make_var(
        addons / "Plugins/CreatorP.Util.1.var",
        b'{"creatorName":"CreatorP","packageName":"Util","dependencies":{}}',
        {"Custom/Scripts/Util.cs": b"class Util {}"},
    )
    (tmp_path / "Saves" / "scene" / "User.json").write_text(
        '{"hair": "CreatorH.FavHair.1:/Custom/Hair/a.vam"}', encoding="utf-8"
    )
    (tmp_path / "Saves" / "Person" / "appearance" / "Look.vap").write_text(
        '{"dress": "CreatorL.FavDress.1:/Custom/Clothing/d.vam"}', encoding="utf-8"
    )

    res = scan_vam_library(tmp_path)
    assert res["corrupted_vars"] == []
    orphan_bases = {o["package_id"].rsplit(".", 1)[0].lower() for o in res["orphan_packages"]}
    assert "creatorh.favhair" not in orphan_bases
    assert "creatorl.favdress" not in orphan_bases
    assert "creatorp.util" not in orphan_bases


def test_addonpackages_passed_directly_never_nests_quarantine_or_plugin(tmp_path: Path) -> None:
    addons = tmp_path / "AddonPackages"
    _make_var(addons / "Studio.Item.1.var", b'{"creatorName":"Studio","packageName":"Item","dependencies":{}}')

    q = quarantine_vars(addons, ["Studio.Item.1.var"], reason="direct_addon_path")
    assert not (addons / "_VaMVaultDoctor_Quarantine").exists()
    assert not (addons / "_VaMVaultDoctor_Backup").exists()
    assert (tmp_path / "_VaMVaultDoctor_Quarantine").is_dir()
    assert "AddonPackages" not in str(get_plugin_target_path(addons))

    rb = rollback_batch(addons, q["batch_id"])
    assert rb["restored_count"] == 1
    assert (addons / "Studio.Item.1.var").is_file()


def test_locked_file_mid_batch_preserves_manifest_and_rollback_avoids_clobber(tmp_path: Path) -> None:
    addons = tmp_path / "AddonPackages"
    _make_var(addons / "A.One.1.var", b'{"creatorName":"A","packageName":"One","dependencies":{}}')
    _make_var(addons / "A.Two.1.var", b'{"creatorName":"A","packageName":"Two","dependencies":{}}')

    real_move = shutil.move
    calls = {"n": 0}

    def flaky_move(src: str, dst: str):
        calls["n"] += 1
        if calls["n"] == 2:
            raise PermissionError("Locked by VaM.exe")
        return real_move(src, dst)

    with patch("doctor.quarantine.shutil.move", side_effect=flaky_move):
        res = quarantine_vars(tmp_path, ["A.One.1.var", "A.Two.1.var"])

    assert len(res["entries"]) == 1
    assert len(res["errors"]) == 1
    assert any(b["batch_id"] == res["batch_id"] for b in list_rollback_batches(tmp_path))

    # User places a newer A.One.1.var -> rollback MUST refuse to overwrite it!
    newer_bytes = b"newer-user-archive"
    (addons / "A.One.1.var").write_bytes(newer_bytes)
    rb = rollback_batch(tmp_path, res["batch_id"])
    assert rb["restored_count"] == 0
    assert len(rb["errors"]) == 1
    assert (addons / "A.One.1.var").read_bytes() == newer_bytes


def test_scene_remapper_spaces_parens_noslash_min_and_atomic_rollback(tmp_path: Path) -> None:
    addons = tmp_path / "AddonPackages"
    scenes = tmp_path / "Saves" / "scene"
    scenes.mkdir(parents=True)
    _make_var(addons / "Studio Name.My Dress (v2).5.var", b'{"creatorName":"Studio Name","packageName":"My Dress (v2)","dependencies":{}}')
    _make_var(addons / "CreatorX.Pkg.30.var", b'{"creatorName":"CreatorX","packageName":"Pkg","dependencies":{}}')

    scene_path = scenes / "Hostile.json"
    scene_path.write_text(
        '{"a":"CreatorX.Pkg.2:Custom/foo.cs","b":"Studio Name.My Dress (v2).1:/Custom/d.vam","c":"CreatorX.Pkg.min3:/Custom/m.cs","d":"CreatorX.Pkg.30:/Custom/ok.cs",}',
        encoding="utf-8",
    )
    orig_sha = _sha256(scene_path)

    analysis = analyze_scene_dependencies(tmp_path)
    froms = {r["from"] for r in analysis["scenes"][0]["remappable"]}
    assert froms == {"CreatorX.Pkg.2", "Studio Name.My Dress (v2).1"}

    remap = remap_scene_dependencies(tmp_path)
    assert remap["total_replacements"] == 2
    updated = scene_path.read_text(encoding="utf-8")
    assert "CreatorX.Pkg.30:Custom/foo.cs" in updated
    assert "Studio Name.My Dress (v2).5:/Custom/d.vam" in updated
    assert "CreatorX.Pkg.min3:/Custom/m.cs" in updated

    rollback_batch(tmp_path, remap["batch_id"])
    assert _sha256(scene_path) == orig_sha


def test_texture_optimizer_palette_trns_protected_maps_and_sha256_rollback(tmp_path: Path) -> None:
    addons = tmp_path / "AddonPackages"
    tex_var = addons / "Tex.Hardening.1.var"
    buf_gloss = io.BytesIO()
    Image.new("RGB", (2600, 2600), (180, 180, 180)).save(buf_gloss, format="PNG")
    _make_var(
        tex_var,
        b'{"creatorName":"Tex","packageName":"Hardening","dependencies":{}}',
        {
            "Custom/Textures/palette_diffuse.png": _palette_png_with_trns((2600, 2600)),
            "Custom/Textures/skin_gloss.png": buf_gloss.getvalue(),
            "Custom/Textures/lace_cutout.png": buf_gloss.getvalue(),
            "Custom/Textures/cloth_nm.png": buf_gloss.getvalue(),
        },
    )
    orig_sha = _sha256(tex_var)

    opt = optimize_var_textures(tmp_path, ["Tex.Hardening.1.var"], max_dim=1024, safe_normals=True)
    assert opt["total_textures_resized"] == 1
    with zipfile.ZipFile(tex_var, "r") as zf:
        assert zf.testzip() is None
        pal = Image.open(io.BytesIO(zf.read("Custom/Textures/palette_diffuse.png")))
        assert pal.size == (1024, 1024)
        assert pal.mode == "RGBA" and pal.getpixel((500, 500))[3] == 0
        for name in ("skin_gloss.png", "lace_cutout.png", "cloth_nm.png"):
            im = Image.open(io.BytesIO(zf.read(f"Custom/Textures/{name}")))
            assert im.size == (2600, 2600)

    rollback_batch(tmp_path, opt["batch_id"])
    assert _sha256(tex_var) == orig_sha


def test_localhost_csrf_blocks_foreign_origin_allows_local() -> None:
    def _call_middleware(method: str, origin: str | None) -> tuple[int, bool]:
        passed_through = False
        sent: list[dict] = []

        async def downstream(scope, receive, send):
            nonlocal passed_through
            passed_through = True
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        async def receive():
            return {"type": "http.request", "body": b""}

        async def send(msg):
            sent.append(msg)

        headers = [(b"origin", origin.encode("latin1"))] if origin else []
        scope = {"type": "http", "method": method, "path": "/api/settings", "headers": headers}
        mw = server.LocalOriginCSRFMiddleware(downstream)
        coro = mw(scope, receive, send)
        try:
            coro.send(None)
        except StopIteration:
            pass
        status = next((m["status"] for m in sent if m["type"] == "http.response.start"), 0)
        return status, passed_through

    # Cross-origin POST from an external website MUST be blocked with 403
    status_bad, reached_bad = _call_middleware("POST", "https://evil.example")
    assert status_bad == 403
    assert reached_bad is False

    # Same-origin localhost POST MUST be allowed
    status_ok, reached_ok = _call_middleware("POST", f"http://127.0.0.1:{config.LOCAL_WEBUI_PORT}")
    assert status_ok == 200
    assert reached_ok is True

    # Local CLI/no-Origin POST MUST be allowed
    status_cli, reached_cli = _call_middleware("POST", None)
    assert status_cli == 200
    assert reached_cli is True
