"""VRAM Texture Bloat Auditor (Free) and Safe Batch Downscaler (Pro) for .VAR packages."""

from __future__ import annotations

import io
import os
import re
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError

from doctor.config import BACKUP_DIR_NAME, QUARANTINE_DIR_NAME
from doctor.quarantine import get_backup_root, make_batch_id, write_manifest
from doctor.var_scanner import resolve_addon_packages_dir, resolve_vam_root

_IMAGE_EXTS = {".png", ".jpg", ".jpeg"}
_SAFE_NORMAL_RE = re.compile(
    r"(^|[_\-./\s])(normal|norm|nrm|nm|n|bump|height|disp|displacement|alpha|opacity|mask|cutout|trans|transparency|rough|roughness|gloss|glossiness|metal|metallic|spec|specular|ao|occ|occlusion|cavity|emissive|sss|subdermal|decal)([_\-./\s]|$)",
    re.IGNORECASE,
)
_EXCLUDED_DIRS = {BACKUP_DIR_NAME.lower(), QUARANTINE_DIR_NAME.lower()}


def is_protected_map(member_name: str) -> bool:
    """Return True if texture path looks like a normal, alpha, or PBR utility map."""
    stem = Path(member_name).stem
    return bool(_SAFE_NORMAL_RE.search(stem))


def estimate_vram_bytes(width: int, height: int) -> int:
    """Estimate GPU RGBA8 + mipchain (~1.33x) VRAM footprint in bytes."""
    return int(width * height * 4 * 1.333)


def _scaled_dimensions(width: int, height: int, max_dim: int) -> tuple[int, int]:
    longest = max(width, height)
    if longest <= max_dim:
        return width, height
    ratio = max_dim / float(longest)
    new_w = max(1, int(round(width * ratio)))
    new_h = max(1, int(round(height * ratio)))
    return new_w, new_h


def audit_vram_bloat(
    vam_dir: Path | str,
    *,
    max_dim_threshold: int = 2048,
    min_file_bytes: int = 4 * 1024 * 1024,
) -> dict[str, Any]:
    """Scan `.var` archives for oversized 4K/8K or >4MB textures without unpacking to disk."""
    root = resolve_vam_root(vam_dir)
    addon_dir = resolve_addon_packages_dir(root)
    if not addon_dir.is_dir():
        raise FileNotFoundError(f"AddonPackages directory not found: {addon_dir}")

    bloated_vars: list[dict[str, Any]] = []
    total_flagged_textures = 0
    total_vram_bytes = 0
    total_savable_vram_bytes = 0
    total_disk_bytes = 0

    for var_path in sorted(addon_dir.rglob("*.var")):
        if any(part.lower() in _EXCLUDED_DIRS for part in var_path.parts):
            continue
        if not var_path.is_file():
            continue
        rel_path = var_path.relative_to(addon_dir).as_posix()
        flagged: list[dict[str, Any]] = []

        try:
            with zipfile.ZipFile(var_path, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    ext = Path(info.filename).suffix.lower()
                    if ext not in _IMAGE_EXTS:
                        continue
                    try:
                        with zf.open(info, "r") as stream:
                            with Image.open(stream) as img:
                                width, height = img.size
                                has_alpha = "A" in img.getbands()
                    except (UnidentifiedImageError, OSError, ValueError):
                        continue

                    oversized_dim = max(width, height) > max_dim_threshold
                    oversized_file = info.file_size > min_file_bytes
                    if not (oversized_dim or oversized_file):
                        continue

                    vram_now = estimate_vram_bytes(width, height)
                    new_w, new_h = _scaled_dimensions(width, height, max_dim_threshold)
                    vram_after = estimate_vram_bytes(new_w, new_h)
                    savings = max(0, vram_now - vram_after)
                    protected = is_protected_map(info.filename)

                    flagged.append(
                        {
                            "member": info.filename,
                            "width": width,
                            "height": height,
                            "target_width": new_w,
                            "target_height": new_h,
                            "file_bytes": info.file_size,
                            "vram_bytes": vram_now,
                            "savable_vram_bytes": savings,
                            "is_protected_map": protected,
                            "has_alpha": has_alpha,
                        }
                    )
        except (zipfile.BadZipFile, OSError, RuntimeError):
            continue

        if flagged:
            pkg_vram = sum(t["vram_bytes"] for t in flagged)
            pkg_save = sum(t["savable_vram_bytes"] for t in flagged)
            pkg_disk = sum(t["file_bytes"] for t in flagged)
            total_flagged_textures += len(flagged)
            total_vram_bytes += pkg_vram
            total_savable_vram_bytes += pkg_save
            total_disk_bytes += pkg_disk
            bloated_vars.append(
                {
                    "rel_path": rel_path,
                    "path": str(var_path),
                    "var_size_bytes": var_path.stat().st_size,
                    "flagged_count": len(flagged),
                    "vram_bytes": pkg_vram,
                    "savable_vram_bytes": pkg_save,
                    "textures": flagged,
                }
            )

    bloated_vars.sort(key=lambda item: item["savable_vram_bytes"], reverse=True)
    return {
        "max_dim_threshold": max_dim_threshold,
        "bloated_var_count": len(bloated_vars),
        "total_flagged_textures": total_flagged_textures,
        "total_vram_bytes": total_vram_bytes,
        "total_savable_vram_bytes": total_savable_vram_bytes,
        "total_flagged_disk_bytes": total_disk_bytes,
        "bloated_vars": bloated_vars,
    }


def _downscale_image_bytes(
    raw_bytes: bytes,
    ext: str,
    max_dim: int,
    *,
    jpeg_quality: int = 90,
) -> tuple[bytes, bool, tuple[int, int], tuple[int, int]]:
    """Resize PNG/JPG image if either dimension exceeds max_dim."""
    with Image.open(io.BytesIO(raw_bytes)) as img:
        orig_w, orig_h = img.size
        if max(orig_w, orig_h) <= max_dim:
            return raw_bytes, False, (orig_w, orig_h), (orig_w, orig_h)

        new_w, new_h = _scaled_dimensions(orig_w, orig_h, max_dim)
        if img.mode.startswith("I;16") or img.mode == "I" or img.mode == "F":
            # Never degrade 16-bit/float displacement/height maps.
            return raw_bytes, False, (orig_w, orig_h), (orig_w, orig_h)
        work = img
        if work.mode == "P":
            work = work.convert("RGBA" if "transparency" in work.info else "RGB")
        elif work.mode == "LA":
            work = work.convert("RGBA")
        resized = work.resize((new_w, new_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        if ext == ".png":
            resized.save(buf, format="PNG", optimize=True)
        else:
            if resized.mode not in ("RGB", "L"):
                resized = resized.convert("RGB")
            resized.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
        return buf.getvalue(), True, (orig_w, orig_h), (new_w, new_h)


def optimize_var_textures(
    vam_dir: Path | str,
    rel_paths: list[str],
    *,
    max_dim: int = 2048,
    safe_normals: bool = True,
    jpeg_quality: int = 90,
) -> dict[str, Any]:
    """Pro: Downscale oversized textures inside selected `.var` archives with full backup."""
    root = resolve_vam_root(vam_dir)
    addon_dir = resolve_addon_packages_dir(root).resolve()
    if not addon_dir.is_dir():
        raise FileNotFoundError(f"AddonPackages directory not found: {addon_dir}")

    target_dim = 1024 if int(max_dim) <= 1024 else 2048
    batch_id = make_batch_id("vram_optimize")
    backup_batch_dir = get_backup_root(root) / batch_id

    entries: list[dict[str, Any]] = []
    optimized_results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    total_textures_resized = 0
    total_vram_saved = 0
    total_disk_saved = 0

    try:
        for rel in rel_paths:
            clean_rel = rel.replace("\\", "/").lstrip("/")
            src = (addon_dir / clean_rel).resolve()
            try:
                src.relative_to(addon_dir)
            except ValueError:
                errors.append({"rel_path": rel, "error": "Path escapes AddonPackages"})
                continue
            if not src.is_file() or src.suffix.lower() != ".var":
                errors.append({"rel_path": rel, "error": "File not found or not a .var archive"})
                continue

            orig_var_size = src.stat().st_size
            tmp_zip = src.parent / f".{src.name}.opt_{os.getpid()}.tmp"
            resized_in_var: list[dict[str, Any]] = []
            var_vram_saved = 0

            try:
                with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(
                    tmp_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
                ) as zout:
                    for info in zin.infolist():
                        if info.is_dir():
                            zout.writestr(info, b"")
                            continue
                        data = zin.read(info.filename)
                        ext = Path(info.filename).suffix.lower()
                        should_try = ext in _IMAGE_EXTS and not (safe_normals and is_protected_map(info.filename))
                        if should_try:
                            try:
                                new_data, changed, (ow, oh), (nw, nh) = _downscale_image_bytes(
                                    data, ext, target_dim, jpeg_quality=jpeg_quality
                                )
                            except (UnidentifiedImageError, OSError, ValueError):
                                changed = False
                                new_data = data
                                ow = oh = nw = nh = 0
                            if changed:
                                data = new_data
                                saved_v = max(0, estimate_vram_bytes(ow, oh) - estimate_vram_bytes(nw, nh))
                                var_vram_saved += saved_v
                                resized_in_var.append(
                                    {
                                        "member": info.filename,
                                        "from": f"{ow}x{oh}",
                                        "to": f"{nw}x{nh}",
                                        "vram_saved_bytes": saved_v,
                                    }
                                )
                        out_info = zipfile.ZipInfo(filename=info.filename, date_time=info.date_time)
                        out_info.compress_type = info.compress_type
                        zout.writestr(out_info, data)

                if not resized_in_var:
                    tmp_zip.unlink(missing_ok=True)
                    optimized_results.append(
                        {
                            "rel_path": clean_rel,
                            "resized_count": 0,
                            "vram_saved_bytes": 0,
                            "disk_saved_bytes": 0,
                            "details": [],
                        }
                    )
                    continue

                # Mandatory ZIP integrity verification before touching original .var
                with zipfile.ZipFile(tmp_zip, "r") as zcheck:
                    bad_member = zcheck.testzip()
                    if bad_member is not None:
                        raise zipfile.BadZipFile(f"Repacked archive failed CRC check on {bad_member}")

                backup_dst = backup_batch_dir / "AddonPackages" / clean_rel
                backup_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(src), str(backup_dst))
                os.replace(str(tmp_zip), str(src))
            except Exception as exc:
                tmp_zip.unlink(missing_ok=True)
                errors.append({"rel_path": clean_rel, "error": f"{type(exc).__name__}: {exc}"})
                continue

            new_var_size = src.stat().st_size
            disk_saved = max(0, orig_var_size - new_var_size)
            total_textures_resized += len(resized_in_var)
            total_vram_saved += var_vram_saved
            total_disk_saved += disk_saved

            entries.append(
                {
                    "action": "copy",
                    "rel_path": clean_rel,
                    "original_path": str(src),
                    "stored_path": str(backup_dst),
                    "orig_size_bytes": orig_var_size,
                    "new_size_bytes": new_var_size,
                }
            )
            optimized_results.append(
                {
                    "rel_path": clean_rel,
                    "resized_count": len(resized_in_var),
                    "vram_saved_bytes": var_vram_saved,
                    "disk_saved_bytes": disk_saved,
                    "details": resized_in_var,
                }
            )
    finally:
        manifest = {
            "batch_id": batch_id,
            "operation": "vram_optimize",
            "max_dim": target_dim,
            "safe_normals": safe_normals,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "vam_dir": str(root),
            "rolled_back": False,
            "total_textures_resized": total_textures_resized,
            "total_vram_saved_bytes": total_vram_saved,
            "entries": entries,
            "errors": errors,
        }
        manifest_path = write_manifest(backup_batch_dir, manifest)
    return {
        "batch_id": batch_id,
        "manifest_path": str(manifest_path),
        "max_dim": target_dim,
        "safe_normals": safe_normals,
        "total_textures_resized": total_textures_resized,
        "total_vram_saved_bytes": total_vram_saved,
        "total_disk_saved_bytes": total_disk_saved,
        "results": optimized_results,
        "errors": errors,
    }
