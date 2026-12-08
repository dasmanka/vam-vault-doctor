"""Virt-A-Mate scene (.json) dependency analyzer and Pro Auto-Remapper with backup."""

from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from doctor.quarantine import get_backup_root, make_batch_id, write_manifest
from doctor.var_scanner import parse_var_identifier, scan_vam_library

# Matches VaM var-prefixed resource paths like "StudioAlpha.LightRig.3:/Custom/..."
_VAR_REF_RE = re.compile(r"([A-Za-z0-9_\-]+\.[A-Za-z0-9_\-.]+\.(?:\d+|latest|min\d+)):(/|\\)")


def _build_installed_index(vam_dir: Path | str) -> tuple[set[str], dict[str, list[tuple[int, str]]]]:
    scan = scan_vam_library(vam_dir)
    exact_lower: set[str] = set()
    by_base: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for pkg in scan["packages"]:
        exact_lower.add(pkg["package_id"].lower())
        ver = pkg["version"] if isinstance(pkg["version"], int) else -1
        by_base[pkg["base_id"].lower()].append((ver, pkg["package_id"]))
    for base_key in by_base:
        by_base[base_key].sort(key=lambda item: item[0], reverse=True)
    return exact_lower, by_base


def _collect_refs_from_obj(obj: Any, out: set[str]) -> None:
    if isinstance(obj, str):
        for match in _VAR_REF_RE.finditer(obj):
            out.add(match.group(1))
    elif isinstance(obj, list):
        for item in obj:
            _collect_refs_from_obj(item, out)
    elif isinstance(obj, dict):
        for val in obj.values():
            _collect_refs_from_obj(val, out)


def _replace_refs_in_obj(obj: Any, mapping: dict[str, str]) -> tuple[Any, int]:
    if isinstance(obj, str):
        count = 0

        def _sub(match: re.Match[str]) -> str:
            nonlocal count
            ref_id = match.group(1)
            sep = match.group(2)
            replacement = mapping.get(ref_id.lower())
            if replacement and replacement != ref_id:
                count += 1
                return f"{replacement}:{sep}"
            return match.group(0)

        new_str = _VAR_REF_RE.sub(_sub, obj)
        return new_str, count
    if isinstance(obj, list):
        total = 0
        out_list = []
        for item in obj:
            new_item, c = _replace_refs_in_obj(item, mapping)
            out_list.append(new_item)
            total += c
        return out_list, total
    if isinstance(obj, dict):
        total = 0
        out_dict = {}
        for k, v in obj.items():
            new_v, c = _replace_refs_in_obj(v, mapping)
            out_dict[k] = new_v
            total += c
        return out_dict, total
    return obj, 0


def analyze_scene_dependencies(vam_dir: Path | str, *, target_mode: str = "installed_latest") -> dict[str, Any]:
    """Analyze Saves/scene/**/*.json files for missing/outdated `.var` version references."""
    root = Path(vam_dir).resolve()
    scenes_dir = root / "Saves" / "scene"
    exact_lower, by_base = _build_installed_index(root)

    if not scenes_dir.is_dir():
        return {"scenes_dir": str(scenes_dir), "scenes": [], "total_remappable": 0}

    scenes_report: list[dict[str, Any]] = []
    total_remappable = 0

    for json_path in sorted(scenes_dir.rglob("*.json")):
        if not json_path.is_file():
            continue
        rel_path = json_path.relative_to(root).as_posix()
        try:
            data = json.loads(json_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            scenes_report.append({"rel_path": rel_path, "error": str(exc), "remappable": [], "unresolvable": []})
            continue

        refs: set[str] = set()
        _collect_refs_from_obj(data, refs)

        remappable: list[dict[str, str]] = []
        unresolvable: list[str] = []
        for ref in sorted(refs):
            if ref.lower() in exact_lower:
                continue
            creator, pkg, ver_raw, _ = parse_var_identifier(ref)
            base_key = f"{creator}.{pkg}".lower()
            installed = by_base.get(base_key, [])
            if ver_raw.lower() == "latest" and installed:
                continue
            if installed:
                best_id = installed[0][1]
                target_id = f"{creator}.{pkg}.latest" if target_mode == "latest" else best_id
                remappable.append({"from": ref, "to": target_id, "installed_latest": best_id})
            else:
                unresolvable.append(ref)

        total_remappable += len(remappable)
        scenes_report.append(
            {
                "rel_path": rel_path,
                "path": str(json_path),
                "total_refs": len(refs),
                "remappable": remappable,
                "unresolvable": unresolvable,
            }
        )

    return {
        "scenes_dir": str(scenes_dir),
        "target_mode": target_mode,
        "scenes": scenes_report,
        "total_remappable": total_remappable,
    }


def remap_scene_dependencies(
    vam_dir: Path | str,
    *,
    scene_rel_paths: list[str] | None = None,
    target_mode: str = "installed_latest",
) -> dict[str, Any]:
    """Pro: Remap broken `.var` references inside selected `.json` scenes with full backup."""
    root = Path(vam_dir).resolve()
    analysis = analyze_scene_dependencies(root, target_mode=target_mode)
    wanted = {p.replace("\\", "/").lstrip("/") for p in scene_rel_paths} if scene_rel_paths else None

    batch_id = make_batch_id("scene_remap")
    backup_batch_dir = get_backup_root(root) / batch_id
    entries: list[dict[str, Any]] = []
    updated_scenes: list[dict[str, Any]] = []
    total_replacements = 0

    for scene in analysis["scenes"]:
        if scene.get("error") or not scene["remappable"]:
            continue
        rel_path = scene["rel_path"]
        if wanted is not None and rel_path not in wanted:
            continue

        src = (root / rel_path).resolve()
        backup_dst = backup_batch_dir / rel_path
        backup_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(src), str(backup_dst))

        data = json.loads(src.read_text(encoding="utf-8-sig"))
        mapping = {item["from"].lower(): item["to"] for item in scene["remappable"]}
        new_data, replacements = _replace_refs_in_obj(data, mapping)
        if replacements > 0:
            src.write_text(json.dumps(new_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            total_replacements += replacements
            entries.append(
                {
                    "action": "copy",
                    "rel_path": rel_path,
                    "original_path": str(src),
                    "stored_path": str(backup_dst),
                    "replacements": replacements,
                }
            )
            updated_scenes.append({"rel_path": rel_path, "replacements": replacements, "changes": scene["remappable"]})

    manifest = {
        "batch_id": batch_id,
        "operation": "scene_remap",
        "target_mode": target_mode,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "vam_dir": str(root),
        "rolled_back": False,
        "total_replacements": total_replacements,
        "entries": entries,
    }
    manifest_path = write_manifest(backup_batch_dir, manifest)
    return {
        "batch_id": batch_id,
        "manifest_path": str(manifest_path),
        "updated_count": len(updated_scenes),
        "total_replacements": total_replacements,
        "updated_scenes": updated_scenes,
    }
