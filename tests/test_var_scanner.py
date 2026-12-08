"""Tests for .VAR ZIP scanning, duplicate detection, dependency graph, and resilience."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from doctor.demo_sandbox import create_demo_sandbox
from doctor.var_scanner import scan_vam_library


def _make_var(
    path: Path,
    meta: dict | None = None,
    *,
    bom: bool = False,
    payload: bytes = b"sample-geometry-data",
    extra_member: str | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if meta is not None:
            raw = json.dumps(meta).encode("utf-8")
            if bom:
                raw = b"\xef\xbb\xbf" + raw
            zf.writestr("meta.json", raw)
        zf.writestr(extra_member or "Custom/Assets/cube.txt", payload)


def test_scanner_detects_duplicates_missing_deps_and_corrupted(tmp_path: Path) -> None:
    addon = tmp_path / "AddonPackages"

    # Duplicate group: StudioA.PropKit v1 and v2 (v1 obsolete)
    v1_path = addon / "StudioA.PropKit.1.var"
    v2_path = addon / "StudioA.PropKit.2.var"
    _make_var(v1_path, {"creatorName": "StudioA", "packageName": "PropKit"}, payload=b"A" * 8000)
    _make_var(v2_path, {"creatorName": "StudioA", "packageName": "PropKit"}, payload=b"B" * 9000)

    # Package with UTF-8 BOM meta.json + nested dependency tree
    scene_var = addon / "Subfolder" / "StudioB.MainStage.1.var"
    _make_var(
        scene_var,
        {
            "creatorName": "StudioB",
            "packageName": "MainStage",
            "dependencies": {
                "StudioA.PropKit.2": {
                    "licenseType": "CC BY",
                    "dependencies": {
                        "StudioC.MissingRig.4": {"licenseType": "CC BY"},
                        "StudioA.PropKit.9": {"licenseType": "CC BY"},
                    },
                }
            },
        },
        bom=True,
        extra_member="Saves/scene/StudioB/main.json",
    )

    # Corrupted .var file (not a valid ZIP)
    corrupt_var = addon / "BrokenCreator.BadArchive.1.var"
    corrupt_var.write_bytes(b"not-a-valid-zip-stream")

    report = scan_vam_library(tmp_path)
    summary = report["summary"]

    assert summary["total_vars"] == 4
    assert summary["valid_vars"] == 3
    assert summary["corrupted_vars"] == 1
    assert summary["duplicate_groups"] == 1
    assert summary["obsolete_vars"] == 1
    assert summary["reclaimable_duplicate_bytes"] == v1_path.stat().st_size

    dup = report["duplicates"][0]
    assert dup["base_id"] == "StudioA.PropKit"
    assert dup["latest_package_id"] == "StudioA.PropKit.2"
    assert dup["obsolete"][0]["package_id"] == "StudioA.PropKit.1"

    missing_by_id = {m["dependency_id"]: m for m in report["missing_dependencies"]}
    assert "StudioC.MissingRig.4" in missing_by_id
    assert "hub.virtamate.com/resources/?q=StudioC.MissingRig" in missing_by_id["StudioC.MissingRig.4"]["hub_search_url"]
    assert missing_by_id["StudioC.MissingRig.4"]["installed_versions"] == []

    # StudioA.PropKit.9 is missing, while v2 and v1 are installed locally
    assert "StudioA.PropKit.9" in missing_by_id
    assert "StudioA.PropKit.2" in missing_by_id["StudioA.PropKit.9"]["installed_versions"]

    assert report["corrupted_vars"][0]["rel_path"] == "BrokenCreator.BadArchive.1.var"


def test_demo_sandbox_generates_six_sfw_vars_and_scans_cleanly(tmp_path: Path) -> None:
    created = create_demo_sandbox(tmp_path / "demo")
    assert created["created_vars"] == 6

    report = scan_vam_library(created["sandbox_dir"])
    assert report["summary"]["valid_vars"] == 6
    assert report["summary"]["corrupted_vars"] == 0
    assert report["summary"]["duplicate_groups"] == 2
    assert report["summary"]["obsolete_vars"] == 2
    assert report["summary"]["missing_dependencies"] == 1
    assert report["missing_dependencies"][0]["dependency_id"] == "StudioDelta.LensPack.4"
