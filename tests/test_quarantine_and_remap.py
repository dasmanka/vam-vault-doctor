"""Tests for Safe Quarantine + 1-Click Rollback and Scene .json Auto-Remapper."""

from __future__ import annotations

import json
from pathlib import Path

from doctor.demo_sandbox import create_demo_sandbox
from doctor.dependency_remapper import analyze_scene_dependencies, remap_scene_dependencies
from doctor.quarantine import list_rollback_batches, quarantine_vars, rollback_batch


def test_safe_quarantine_and_full_rollback(tmp_path: Path) -> None:
    sandbox = Path(create_demo_sandbox(tmp_path / "vam")["sandbox_dir"])
    obsolete_rel = "StudioAlpha.LightRig.1.var"
    orig_file = sandbox / "AddonPackages" / obsolete_rel
    orig_bytes = orig_file.read_bytes()

    manifest = quarantine_vars(sandbox, [obsolete_rel], reason="obsolete_duplicate")
    assert len(manifest["entries"]) == 1
    assert not orig_file.exists()

    quarantined_file = Path(manifest["entries"][0]["stored_path"])
    assert quarantined_file.is_file()
    assert "_VaMVaultDoctor_Quarantine" in str(quarantined_file)
    assert quarantined_file.read_bytes() == orig_bytes
    assert Path(manifest["manifest_path"]).is_file()

    # Rollback restores the file byte-for-byte
    rb = rollback_batch(sandbox, manifest["batch_id"])
    assert rb["restored_count"] == 1
    assert rb["errors"] == []
    assert orig_file.is_file()
    assert orig_file.read_bytes() == orig_bytes
    assert not quarantined_file.exists()

    # Second rollback is idempotent
    rb2 = rollback_batch(sandbox, manifest["batch_id"])
    assert rb2["already_rolled_back"] is True


def test_scene_dependency_remap_creates_backup_and_rolls_back(tmp_path: Path) -> None:
    sandbox = Path(create_demo_sandbox(tmp_path / "vam")["sandbox_dir"])
    scene_rel = "Saves/scene/DemoStudio/benchmark_stage.json"
    scene_path = sandbox / scene_rel
    original_text = scene_path.read_text(encoding="utf-8")

    analysis = analyze_scene_dependencies(sandbox, target_mode="installed_latest")
    assert analysis["total_remappable"] == 2
    scene_entry = analysis["scenes"][0]
    remap_pairs = {(item["from"], item["to"]) for item in scene_entry["remappable"]}
    assert ("StudioAlpha.LightRig.2", "StudioAlpha.LightRig.3") in remap_pairs
    assert ("StudioBeta.StageProps.4", "StudioBeta.StageProps.5") in remap_pairs

    result = remap_scene_dependencies(sandbox, scene_rel_paths=[scene_rel], target_mode="installed_latest")
    assert result["updated_count"] == 1
    assert result["total_replacements"] == 2
    assert Path(result["manifest_path"]).is_file()

    updated_data = json.loads(scene_path.read_text(encoding="utf-8"))
    storable = updated_data["atoms"][0]["storables"][0]
    assert storable["assetUrl"].startswith("StudioAlpha.LightRig.3:/")
    assert storable["floorTexture"].startswith("StudioBeta.StageProps.5:/")

    # Verify backup exists in _VaMVaultDoctor_Backup and rollback restores exact original scene
    batches = list_rollback_batches(sandbox)
    assert any(b["batch_id"] == result["batch_id"] for b in batches)

    rb = rollback_batch(sandbox, result["batch_id"])
    assert rb["restored_count"] == 1
    assert scene_path.read_text(encoding="utf-8") == original_text


def test_scene_remap_latest_alias_mode(tmp_path: Path) -> None:
    sandbox = Path(create_demo_sandbox(tmp_path / "vam")["sandbox_dir"])
    scene_rel = "Saves/scene/DemoStudio/benchmark_stage.json"
    scene_path = sandbox / scene_rel

    result = remap_scene_dependencies(sandbox, scene_rel_paths=[scene_rel], target_mode="latest")
    assert result["total_replacements"] == 2
    updated_data = json.loads(scene_path.read_text(encoding="utf-8"))
    storable = updated_data["atoms"][0]["storables"][0]
    assert storable["assetUrl"].startswith("StudioAlpha.LightRig.latest:/")
    assert storable["floorTexture"].startswith("StudioBeta.StageProps.latest:/")
