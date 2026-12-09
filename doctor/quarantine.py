"""Non-destructive Safe Quarantine and unified 1-Click Rollback manager.

Strict safety guarantees:
- User `.var` files are NEVER deleted (`os.remove` / `unlink` are never called on them).
- Quarantine moves `.var` files into `<VaM_Dir>/_VaMVaultDoctor_Quarantine/<batch_id>/`.
- Every modifying operation records a rollback manifest in
  `<VaM_Dir>/_VaMVaultDoctor_Backup/<batch_id>/manifest.json`.
"""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from doctor.config import BACKUP_DIR_NAME, QUARANTINE_DIR_NAME
from doctor.var_scanner import resolve_addon_packages_dir, resolve_vam_root


def make_batch_id(operation: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    safe_op = "".join(ch for ch in operation.lower() if ch.isalnum() or ch == "_")
    return f"{stamp}_{safe_op}"


def get_backup_root(vam_dir: Path | str) -> Path:
    return resolve_vam_root(vam_dir) / BACKUP_DIR_NAME


def get_quarantine_root(vam_dir: Path | str) -> Path:
    return resolve_vam_root(vam_dir) / QUARANTINE_DIR_NAME


def write_manifest(backup_batch_dir: Path, manifest: dict[str, Any]) -> Path:
    backup_batch_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = backup_batch_dir / "manifest.json"
    tmp_path = backup_batch_dir / "manifest.json.tmp"
    tmp_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(str(tmp_path), str(manifest_path))
    return manifest_path


def _ensure_within(child: Path, parent: Path) -> None:
    child_resolved = child.resolve()
    parent_resolved = parent.resolve()
    try:
        child_resolved.relative_to(parent_resolved)
    except ValueError as exc:
        raise ValueError(f"Refusing path outside allowed root: {child}") from exc


def quarantine_vars(
    vam_dir: Path | str,
    rel_paths: list[str],
    *,
    reason: str = "duplicate_or_orphan",
) -> dict[str, Any]:
    """Safely move selected AddonPackages `.var` files into `_VaMVaultDoctor_Quarantine/`."""
    root = resolve_vam_root(vam_dir)
    addon_dir = resolve_addon_packages_dir(root).resolve()
    if not addon_dir.is_dir():
        raise FileNotFoundError(f"AddonPackages directory not found: {addon_dir}")

    batch_id = make_batch_id("quarantine")
    quarantine_batch_dir = get_quarantine_root(root) / batch_id
    backup_batch_dir = get_backup_root(root) / batch_id

    moved_entries: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    errors: list[dict[str, str]] = []
    total_bytes = 0

    try:
        for rel in rel_paths:
            clean_rel = rel.replace("\\", "/").lstrip("/")
            src = (addon_dir / clean_rel).resolve()
            try:
                _ensure_within(src, addon_dir)
            except ValueError as exc:
                skipped.append({"rel_path": rel, "error": str(exc)})
                continue

            if not src.is_file() or src.suffix.lower() != ".var":
                skipped.append({"rel_path": rel, "error": "File not found or not a .var archive"})
                continue

            try:
                size = src.stat().st_size
                dst = quarantine_batch_dir / clean_rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
            except OSError as exc:
                err_item = {"rel_path": clean_rel, "error": f"Locked or inaccessible file: {exc}"}
                skipped.append(err_item)
                errors.append(err_item)
                continue

            total_bytes += size
            moved_entries.append(
                {
                    "action": "move",
                    "rel_path": clean_rel,
                    "original_path": str(src),
                    "stored_path": str(dst),
                    "size_bytes": size,
                }
            )
    finally:
        manifest = {
            "batch_id": batch_id,
            "operation": "quarantine",
            "reason": reason,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "vam_dir": str(root),
            "rolled_back": False,
            "total_bytes": total_bytes,
            "entries": moved_entries,
            "skipped": skipped,
            "errors": errors,
        }
        manifest_path = write_manifest(backup_batch_dir, manifest)

    manifest["manifest_path"] = str(manifest_path)
    return manifest


def list_rollback_batches(vam_dir: Path | str) -> list[dict[str, Any]]:
    """Return all backup/quarantine manifests in newest-first order."""
    backup_root = get_backup_root(vam_dir)
    if not backup_root.is_dir():
        return []
    batches: list[dict[str, Any]] = []
    for manifest_path in sorted(backup_root.glob("*/manifest.json"), reverse=True):
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data["manifest_path"] = str(manifest_path)
                batches.append(data)
        except (OSError, json.JSONDecodeError):
            continue
    return batches


def rollback_batch(vam_dir: Path | str, batch_id: str) -> dict[str, Any]:
    """Restore all files modified or quarantined in a recorded backup batch."""
    root = resolve_vam_root(vam_dir)
    backup_root = get_backup_root(root).resolve()
    quarantine_root = get_quarantine_root(root).resolve()
    manifest_path = (backup_root / batch_id / "manifest.json").resolve()
    _ensure_within(manifest_path, backup_root)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Rollback manifest not found for batch: {batch_id}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("rolled_back"):
        return {
            "batch_id": batch_id,
            "operation": manifest.get("operation"),
            "restored_count": 0,
            "already_rolled_back": True,
            "errors": [],
        }

    restored: list[str] = []
    errors: list[dict[str, str]] = []
    for entry in manifest.get("entries", []):
        orig = Path(entry["original_path"]).resolve()
        stored = Path(entry["stored_path"]).resolve()
        action = entry.get("action", "copy")
        try:
            _ensure_within(orig, root)
            allowed_stored_root = quarantine_root if action == "move" and str(stored).startswith(str(quarantine_root)) else backup_root
            _ensure_within(stored, allowed_stored_root)
        except ValueError as exc:
            errors.append({"path": str(orig), "error": str(exc)})
            continue

        if not stored.is_file():
            errors.append({"path": str(orig), "error": f"Backup file missing: {stored}"})
            continue

        try:
            orig.parent.mkdir(parents=True, exist_ok=True)
            if action == "move":
                if orig.exists():
                    errors.append({
                        "path": str(orig),
                        "error": "Destination file already exists; refusing to overwrite newer file",
                    })
                    continue
                shutil.move(str(stored), str(orig))
            else:
                tmp_restore = orig.parent / f".{orig.name}.restore_{os.getpid()}.tmp"
                try:
                    shutil.copy2(str(stored), str(tmp_restore))
                    os.replace(str(tmp_restore), str(orig))
                finally:
                    tmp_restore.unlink(missing_ok=True)
            restored.append(str(orig))
        except OSError as exc:
            errors.append({"path": str(orig), "error": f"Restore failed (file may be locked): {exc}"})

    manifest["rolled_back"] = len(errors) == 0
    manifest["rolled_back_at_utc"] = datetime.now(timezone.utc).isoformat()
    write_manifest(manifest_path.parent, manifest)

    return {
        "batch_id": batch_id,
        "operation": manifest.get("operation"),
        "restored_count": len(restored),
        "restored_paths": restored,
        "already_rolled_back": False,
        "errors": errors,
    }
