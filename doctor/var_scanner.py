"""Fast non-extracting .VAR package scanner and dependency graph analyzer."""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import zipfile
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from doctor.config import BACKUP_DIR_NAME, QUARANTINE_DIR_NAME

_VAR_ID_RE = re.compile(r"^([^.]+)\.(.+)\.(\d+|latest|min\d+)$", re.IGNORECASE)
_EXCLUDED_DIR_NAMES = {BACKUP_DIR_NAME.lower(), QUARANTINE_DIR_NAME.lower()}
_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")
# Shared regex matching VaM .var references in .json/.vap files (spaces/parens + optional '/' after ':').
VAR_REF_RE = re.compile(
    r'(?P<ref>(?P<creator>[^./\\:"\r\n,\{\}\[\]]+)\.(?P<pkg>[^/\\:"\r\n,\{\}\[\]]+)\.(?P<ver>\d+|latest|min\d+)):(?P<sep>[/\\]?)(?=[A-Za-z_])',
    re.IGNORECASE,
)


def loads_tolerant_json(text: str) -> Any:
    """Parse standard JSON, falling back to VaM SimpleJSON trailing-comma cleanup."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        cleaned = _TRAILING_COMMA_RE.sub(r"\1", text)
        return json.loads(cleaned)


def resolve_vam_root(vam_dir: Path | str) -> Path:
    """Resolve the true Virt-A-Mate root even if user selected AddonPackages/ directly."""
    root = Path(vam_dir).resolve()
    if root.name.lower() == "addonpackages" and not (root / "AddonPackages").is_dir():
        return root.parent
    return root


def _collect_local_user_references(root: Path) -> set[str]:
    """Collect base_id (creator.pkg, lower) referenced by local Saves/ and Custom/ .json/.vap files."""
    refs: set[str] = set()
    for base in (root / "Saves", root / "Custom"):
        if not base.is_dir():
            continue
        for ext in ("*.json", "*.vap"):
            for fp in base.rglob(ext):
                try:
                    if not fp.is_file() or fp.stat().st_size > 32 * 1024 * 1024:
                        continue
                    text = fp.read_text(encoding="utf-8-sig", errors="ignore")
                except OSError:
                    continue
                for m in VAR_REF_RE.finditer(text):
                    c = m.group("creator").strip()
                    p = m.group("pkg").strip()
                    if c and p:
                        refs.add(f"{c}.{p}".lower())
    return refs


@dataclass
class VarPackageInfo:
    package_id: str          # e.g. "StudioAlpha.LightRig.3"
    base_id: str             # e.g. "StudioAlpha.LightRig"
    creator: str
    package_name: str
    version: int | None
    version_raw: str
    path: str                # absolute path string
    rel_path: str            # relative to AddonPackages
    size_bytes: int
    dependencies: list[str] = field(default_factory=list)
    content_count: int = 0
    has_scenes: bool = False
    has_plugins: bool = False


@dataclass
class DuplicateGroup:
    base_id: str
    latest_package_id: str
    latest_version: int | None
    latest_rel_path: str
    obsolete: list[dict[str, Any]]
    reclaimable_bytes: int


@dataclass
class MissingDependency:
    dependency_id: str
    base_id: str
    required_version: str
    installed_versions: list[str]
    required_by: list[str]
    hub_search_url: str


@dataclass
class CorruptedVar:
    rel_path: str
    path: str
    size_bytes: int
    error: str


def parse_var_identifier(identifier: str) -> tuple[str, str, str, int | None]:
    """Parse 'Creator.PackageName.3' into (creator, package_name, version_raw, version_int)."""
    clean = identifier.strip()
    if clean.lower().endswith(".var"):
        clean = clean[:-4]
    match = _VAR_ID_RE.match(clean)
    if not match:
        parts = clean.split(".")
        if len(parts) >= 3:
            creator = parts[0]
            ver_raw = parts[-1]
            pkg = ".".join(parts[1:-1])
            ver_int = int(ver_raw) if ver_raw.isdigit() else None
            return creator, pkg, ver_raw, ver_int
        return "", clean, "", None
    creator, pkg, ver_raw = match.group(1), match.group(2), match.group(3)
    ver_int = int(ver_raw) if ver_raw.isdigit() else None
    return creator, pkg, ver_raw, ver_int


def _extract_nested_dependencies(deps_obj: Any, out: set[str]) -> None:
    """Recursively collect dependency IDs from VaM meta.json 'dependencies' trees."""
    if not isinstance(deps_obj, dict):
        return
    for dep_key, dep_meta in deps_obj.items():
        if isinstance(dep_key, str) and dep_key.strip():
            out.add(dep_key.strip())
        if isinstance(dep_meta, dict) and "dependencies" in dep_meta:
            _extract_nested_dependencies(dep_meta.get("dependencies"), out)


def _read_single_var(var_path: Path, addon_dir: Path) -> tuple[VarPackageInfo | None, CorruptedVar | None]:
    rel_path = var_path.relative_to(addon_dir).as_posix()
    try:
        size_bytes = var_path.stat().st_size
    except OSError as exc:
        return None, CorruptedVar(rel_path=rel_path, path=str(var_path), size_bytes=0, error=str(exc))

    creator, pkg_name, ver_raw, ver_int = parse_var_identifier(var_path.name)
    if not creator or not pkg_name:
        return None, CorruptedVar(
            rel_path=rel_path, path=str(var_path), size_bytes=size_bytes,
            error="Invalid .var filename format (expected Creator.Package.Version.var)",
        )

    deps: set[str] = set()
    content_count = 0
    has_scenes = False
    has_plugins = False

    try:
        with zipfile.ZipFile(var_path, "r") as zf:
            names = zf.namelist()
            content_count = len(names)
            lower_names = [n.lower() for n in names]
            has_scenes = any(n.endswith(".json") and "saves/scene/" in n for n in lower_names)
            has_plugins = any(n.endswith((".cs", ".cslist")) for n in lower_names)
            meta_name = next((n for n in names if n.lower() == "meta.json"), None)
            if meta_name is not None:
                raw_bytes = zf.read(meta_name)
                text = raw_bytes.decode("utf-8-sig", errors="replace")
                meta = loads_tolerant_json(text)
                if isinstance(meta, dict):
                    meta_creator = str(meta.get("creatorName") or "").strip()
                    meta_pkg = str(meta.get("packageName") or "").strip()
                    if meta_creator:
                        creator = meta_creator
                    if meta_pkg:
                        pkg_name = meta_pkg
                    _extract_nested_dependencies(meta.get("dependencies"), deps)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, OSError, json.JSONDecodeError) as exc:
        return None, CorruptedVar(
            rel_path=rel_path, path=str(var_path), size_bytes=size_bytes,
            error=f"{type(exc).__name__}: {exc}",
        )

    base_id = f"{creator}.{pkg_name}"
    package_id = f"{base_id}.{ver_raw}" if ver_raw else base_id
    return VarPackageInfo(
        package_id=package_id,
        base_id=base_id,
        creator=creator,
        package_name=pkg_name,
        version=ver_int,
        version_raw=ver_raw,
        path=str(var_path),
        rel_path=rel_path,
        size_bytes=size_bytes,
        dependencies=sorted(deps),
        content_count=content_count,
        has_scenes=has_scenes,
        has_plugins=has_plugins,
    ), None


def resolve_addon_packages_dir(vam_dir: Path | str) -> Path:
    root = resolve_vam_root(vam_dir)
    return root / "AddonPackages"


def build_hub_search_url(base_id: str) -> str:
    query = urllib.parse.quote_plus(base_id)
    return f"https://hub.virtamate.com/resources/?q={query}"


def _is_dependency_satisfied(
    dep_id: str,
    installed_exact_lower: set[str],
    installed_versions_by_base: dict[str, list[VarPackageInfo]],
) -> bool:
    if dep_id.lower() in installed_exact_lower:
        return True
    creator, pkg, ver_raw, _ = parse_var_identifier(dep_id)
    base_key = f"{creator}.{pkg}".lower()
    candidates = installed_versions_by_base.get(base_key, [])
    if not candidates:
        return False
    ver_lower = ver_raw.lower()
    if ver_lower == "latest":
        return True
    if ver_lower.startswith("min") and ver_lower[3:].isdigit():
        min_ver = int(ver_lower[3:])
        return any((c.version or 0) >= min_ver for c in candidates)
    return False


def scan_vam_library(vam_dir: Path | str) -> dict[str, Any]:
    """Scan AddonPackages/*.var without extracting archives to disk."""
    started = time.perf_counter()
    root = resolve_vam_root(vam_dir)
    addon_dir = resolve_addon_packages_dir(root)

    if not addon_dir.is_dir():
        raise FileNotFoundError(f"AddonPackages directory not found: {addon_dir}")

    packages: list[VarPackageInfo] = []
    corrupted: list[CorruptedVar] = []

    for var_path in sorted(addon_dir.rglob("*.var")):
        if any(part.lower() in _EXCLUDED_DIR_NAMES for part in var_path.parts):
            continue
        if not var_path.is_file():
            continue
        pkg, err = _read_single_var(var_path, addon_dir)
        if err is not None:
            corrupted.append(err)
        elif pkg is not None:
            packages.append(pkg)

    by_base: dict[str, list[VarPackageInfo]] = defaultdict(list)
    installed_exact_lower: set[str] = set()
    for pkg in packages:
        by_base[pkg.base_id.lower()].append(pkg)
        installed_exact_lower.add(pkg.package_id.lower())

    duplicates: list[DuplicateGroup] = []
    reclaimable_duplicate_bytes = 0
    for group in by_base.values():
        if len(group) < 2:
            continue
        ordered = sorted(
            group,
            key=lambda p: (p.version if p.version is not None else -1, p.size_bytes, p.rel_path),
            reverse=True,
        )
        latest = ordered[0]
        obsolete_list = ordered[1:]
        reclaim = sum(p.size_bytes for p in obsolete_list)
        reclaimable_duplicate_bytes += reclaim
        duplicates.append(
            DuplicateGroup(
                base_id=latest.base_id,
                latest_package_id=latest.package_id,
                latest_version=latest.version,
                latest_rel_path=latest.rel_path,
                obsolete=[
                    {
                        "package_id": p.package_id,
                        "version": p.version,
                        "version_raw": p.version_raw,
                        "rel_path": p.rel_path,
                        "path": p.path,
                        "size_bytes": p.size_bytes,
                    }
                    for p in obsolete_list
                ],
                reclaimable_bytes=reclaim,
            )
        )
    duplicates.sort(key=lambda d: d.reclaimable_bytes, reverse=True)

    missing_map: dict[str, set[str]] = defaultdict(set)
    referenced_bases: set[str] = _collect_local_user_references(root)
    for pkg in packages:
        for dep_id in pkg.dependencies:
            c, p_name, _, _ = parse_var_identifier(dep_id)
            if c and p_name:
                referenced_bases.add(f"{c}.{p_name}".lower())
            if not _is_dependency_satisfied(dep_id, installed_exact_lower, by_base):
                missing_map[dep_id].add(pkg.package_id)

    missing_deps: list[MissingDependency] = []
    for dep_id, requirers in sorted(missing_map.items()):
        c, p_name, ver_raw, _ = parse_var_identifier(dep_id)
        base_id = f"{c}.{p_name}" if c and p_name else dep_id
        installed_alts = sorted(
            (p.package_id for p in by_base.get(base_id.lower(), [])),
            reverse=True,
        )
        missing_deps.append(
            MissingDependency(
                dependency_id=dep_id,
                base_id=base_id,
                required_version=ver_raw or "unknown",
                installed_versions=installed_alts,
                required_by=sorted(requirers),
                hub_search_url=build_hub_search_url(base_id),
            )
        )

    orphan_packages = [
        {
            "package_id": p.package_id,
            "rel_path": p.rel_path,
            "path": p.path,
            "size_bytes": p.size_bytes,
        }
        for p in packages
        if not p.has_scenes and not p.has_plugins and p.base_id.lower() not in referenced_bases
    ]

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    total_size_bytes = sum(p.size_bytes for p in packages) + sum(c.size_bytes for c in corrupted)

    return {
        "vam_dir": str(root),
        "addon_dir": str(addon_dir),
        "scan_ms": elapsed_ms,
        "summary": {
            "total_vars": len(packages) + len(corrupted),
            "valid_vars": len(packages),
            "corrupted_vars": len(corrupted),
            "total_size_bytes": total_size_bytes,
            "duplicate_groups": len(duplicates),
            "obsolete_vars": sum(len(d.obsolete) for d in duplicates),
            "reclaimable_duplicate_bytes": reclaimable_duplicate_bytes,
            "missing_dependencies": len(missing_deps),
            "orphan_packages": len(orphan_packages),
        },
        "packages": [asdict(p) for p in packages],
        "duplicates": [asdict(d) for d in duplicates],
        "missing_dependencies": [asdict(m) for m in missing_deps],
        "orphan_packages": orphan_packages,
        "corrupted_vars": [asdict(c) for c in corrupted],
    }
