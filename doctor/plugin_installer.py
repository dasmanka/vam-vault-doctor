"""1-click installer and status checker for the FrameGuardHUD.cs Virt-A-Mate plugin."""

from __future__ import annotations

import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from doctor.config import PLUGIN_SOURCE_PATH
from doctor.quarantine import get_backup_root, make_batch_id, write_manifest
from doctor.var_scanner import resolve_vam_root


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get_plugin_target_path(vam_dir: Path | str) -> Path:
    return resolve_vam_root(vam_dir) / "Custom" / "Scripts" / "FrameGuard" / "FrameGuardHUD.cs"


def get_plugin_status(vam_dir: Path | str, *, source_path: Path = PLUGIN_SOURCE_PATH) -> dict[str, Any]:
    target = get_plugin_target_path(vam_dir)
    source_exists = source_path.is_file()
    installed = target.is_file()
    up_to_date = False
    if source_exists and installed:
        try:
            up_to_date = _sha256(source_path) == _sha256(target)
        except OSError:
            up_to_date = False
    return {
        "installed": installed,
        "up_to_date": up_to_date,
        "source_path": str(source_path),
        "target_path": str(target),
        "relative_target": "Custom/Scripts/FrameGuard/FrameGuardHUD.cs",
    }


def install_frameguard_plugin(
    vam_dir: Path | str,
    *,
    source_path: Path = PLUGIN_SOURCE_PATH,
) -> dict[str, Any]:
    """Copy bundled FrameGuardHUD.cs into <VaM_Dir>/Custom/Scripts/FrameGuard/."""
    if not source_path.is_file():
        raise FileNotFoundError(f"Bundled plugin not found: {source_path}")

    root = resolve_vam_root(vam_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"VaM directory not found: {root}")

    target = get_plugin_target_path(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(str(source_path), str(target))

    status = get_plugin_status(root, source_path=source_path)
    status["action"] = "installed"
    return status


def uninstall_frameguard_plugin(vam_dir: Path | str) -> dict[str, Any]:
    """Safely archive and remove FrameGuardHUD.cs from <VaM_Dir>/Custom/Scripts/FrameGuard/."""
    root = resolve_vam_root(vam_dir)
    target = get_plugin_target_path(root)
    if not target.is_file():
        return {"installed": False, "action": "not_installed", "target_path": str(target)}

    batch_id = make_batch_id("plugin_uninstall")
    backup_dir = get_backup_root(root) / batch_id
    stored = backup_dir / "Custom" / "Scripts" / "FrameGuard" / "FrameGuardHUD.cs"
    stored.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(target), str(stored))

    manifest = {
        "batch_id": batch_id,
        "operation": "plugin_uninstall",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "vam_dir": str(root),
        "rolled_back": False,
        "entries": [
            {
                "action": "move",
                "rel_path": "Custom/Scripts/FrameGuard/FrameGuardHUD.cs",
                "original_path": str(target),
                "stored_path": str(stored),
            }
        ],
    }
    write_manifest(backup_dir, manifest)

    return {
        "installed": False,
        "action": "uninstalled",
        "batch_id": batch_id,
        "target_path": str(target),
    }
