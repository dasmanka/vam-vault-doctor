"""Tests for 4K/8K VRAM texture bloat audit, Safe Normals downscale, backup, and rollback."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from PIL import Image

from doctor.quarantine import rollback_batch
from doctor.texture_optimizer import audit_vram_bloat, optimize_var_textures


def _png_bytes(width: int, height: int, color: tuple[int, int, int]) -> bytes:
    img = Image.new("RGB", (width, height), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG", compress_level=1)
    return buf.getvalue()


def _read_image_dims_from_var(var_path: Path, member: str) -> tuple[int, int]:
    with zipfile.ZipFile(var_path, "r") as zf:
        with Image.open(io.BytesIO(zf.read(member))) as img:
            return img.size


def test_vram_audit_and_pro_downscale_with_safe_normals_and_rollback(tmp_path: Path) -> None:
    addon = tmp_path / "AddonPackages"
    addon.mkdir(parents=True)
    var_rel = "StudioGeo.Materials.1.var"
    var_path = addon / var_rel

    meta = {"creatorName": "StudioGeo", "packageName": "Materials", "dependencies": {}}
    albedo_4k = _png_bytes(4096, 4096, (40, 120, 200))
    normal_4k = _png_bytes(4096, 4096, (128, 128, 255))

    with zipfile.ZipFile(var_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("meta.json", json.dumps(meta))
        zf.writestr("Custom/Textures/panel_albedo.png", albedo_4k)
        zf.writestr("Custom/Textures/panel_normal.png", normal_4k)

    orig_bytes = var_path.read_bytes()

    # 1. Free audit detects 4K textures and flags normal map as protected
    audit = audit_vram_bloat(tmp_path, max_dim_threshold=2048)
    assert audit["bloated_var_count"] == 1
    assert audit["total_flagged_textures"] == 2
    assert audit["total_savable_vram_bytes"] > 0

    tex_by_name = {t["member"]: t for t in audit["bloated_vars"][0]["textures"]}
    assert tex_by_name["Custom/Textures/panel_albedo.png"]["width"] == 4096
    assert tex_by_name["Custom/Textures/panel_albedo.png"]["is_protected_map"] is False
    assert tex_by_name["Custom/Textures/panel_normal.png"]["is_protected_map"] is True

    # 2. Pro optimization with safe_normals=True downscales albedo to 2048x2048, keeps normal 4096x4096
    opt = optimize_var_textures(tmp_path, [var_rel], max_dim=2048, safe_normals=True)
    assert opt["errors"] == []
    assert opt["total_textures_resized"] == 1
    assert opt["total_vram_saved_bytes"] > 0
    assert Path(opt["manifest_path"]).is_file()

    assert _read_image_dims_from_var(var_path, "Custom/Textures/panel_albedo.png") == (2048, 2048)
    assert _read_image_dims_from_var(var_path, "Custom/Textures/panel_normal.png") == (4096, 4096)

    # Ensure meta.json survived untouched
    with zipfile.ZipFile(var_path, "r") as zf:
        loaded_meta = json.loads(zf.read("meta.json").decode("utf-8"))
        assert loaded_meta["packageName"] == "Materials"

    # Backup holds original exact archive
    backup_manifest = json.loads(Path(opt["manifest_path"]).read_text(encoding="utf-8"))
    backup_var = Path(backup_manifest["entries"][0]["stored_path"])
    assert backup_var.is_file()
    assert backup_var.read_bytes() == orig_bytes

    # 3. 1-Click Rollback restores original 4096x4096 .var byte-for-byte
    rb = rollback_batch(tmp_path, opt["batch_id"])
    assert rb["restored_count"] == 1
    assert var_path.read_bytes() == orig_bytes
    assert _read_image_dims_from_var(var_path, "Custom/Textures/panel_albedo.png") == (4096, 4096)
