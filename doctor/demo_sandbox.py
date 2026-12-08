"""100% SFW synthetic Virt-A-Mate Demo Sandbox generator for safe testing."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from doctor.config import PROJECT_ROOT


def _make_geometric_png(width: int, height: int, bg: tuple[int, int, int], accent: tuple[int, int, int]) -> bytes:
    """Create a fast geometric grid PNG without slow per-pixel loops."""
    img = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(img)
    step = max(32, width // 16)
    for x in range(0, width, step):
        draw.line([(x, 0), (x, height)], fill=accent, width=max(2, width // 512))
    for y in range(0, height, step):
        draw.line([(0, y), (width, y)], fill=accent, width=max(2, height // 512))
    draw.rectangle(
        [width // 4, height // 4, (width * 3) // 4, (height * 3) // 4],
        outline=accent,
        width=max(4, width // 256),
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG", compress_level=1)
    return buf.getvalue()


def _write_var_archive(
    var_path: Path,
    *,
    creator: str,
    package_name: str,
    dependencies: dict[str, Any] | None = None,
    extra_files: dict[str, bytes] | None = None,
) -> None:
    meta = {
        "licenseType": "CC BY",
        "creatorName": creator,
        "packageName": package_name,
        "standardReferenceVersionOption": "Latest",
        "description": f"Synthetic SFW benchmark package {creator}.{package_name}",
        "dependencies": dependencies or {},
    }
    var_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(var_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("meta.json", json.dumps(meta, indent=2))
        for member, payload in (extra_files or {}).items():
            zf.writestr(member, payload)


def create_demo_sandbox(target_dir: Path | str | None = None) -> dict[str, Any]:
    """Generate a clean 100% SFW Virt-A-Mate test folder with 6 synthetic .var archives."""
    sandbox_root = Path(target_dir) if target_dir else (PROJECT_ROOT / "demo_sandbox")
    sandbox_root = sandbox_root.resolve()
    addon_dir = sandbox_root / "AddonPackages"
    scenes_dir = sandbox_root / "Saves" / "scene" / "DemoStudio"
    addon_dir.mkdir(parents=True, exist_ok=True)
    scenes_dir.mkdir(parents=True, exist_ok=True)
    (sandbox_root / "Custom" / "Scripts").mkdir(parents=True, exist_ok=True)

    small_grid = _make_geometric_png(512, 512, (28, 36, 48), (64, 180, 220))
    hd_grid = _make_geometric_png(1024, 1024, (24, 42, 38), (80, 210, 160))
    uhd_albedo = _make_geometric_png(4096, 4096, (32, 34, 46), (235, 160, 60))
    uhd_normal = _make_geometric_png(4096, 4096, (128, 128, 255), (140, 140, 255))

    # 1 & 2: Duplicate group A (LightRig v1 obsolete, v3 latest)
    _write_var_archive(
        addon_dir / "StudioAlpha.LightRig.1.var",
        creator="StudioAlpha",
        package_name="LightRig",
        extra_files={"Custom/Textures/light_panel.png": small_grid},
    )
    _write_var_archive(
        addon_dir / "StudioAlpha.LightRig.3.var",
        creator="StudioAlpha",
        package_name="LightRig",
        extra_files={"Custom/Textures/light_panel.png": hd_grid},
    )

    # 3 & 4: Duplicate group B (StageProps v2 obsolete, v5 latest with 4K textures)
    _write_var_archive(
        addon_dir / "StudioBeta.StageProps.2.var",
        creator="StudioBeta",
        package_name="StageProps",
        extra_files={"Custom/Textures/stage_floor.png": small_grid},
    )
    _write_var_archive(
        addon_dir / "StudioBeta.StageProps.5.var",
        creator="StudioBeta",
        package_name="StageProps",
        extra_files={
            "Custom/Textures/stage_floor_albedo.png": uhd_albedo,
            "Custom/Textures/stage_floor_normal.png": uhd_normal,
        },
    )

    # 5: Scene package referencing installed LightRig.3 + missing StudioDelta.LensPack.4
    _write_var_archive(
        addon_dir / "StudioGamma.CameraSuite.1.var",
        creator="StudioGamma",
        package_name="CameraSuite",
        dependencies={
            "StudioAlpha.LightRig.3": {"licenseType": "CC BY"},
            "StudioDelta.LensPack.4": {"licenseType": "CC BY"},
        },
        extra_files={
            "Saves/scene/StudioGamma/camera_test.json": json.dumps({"sceneName": "CameraTest"}).encode("utf-8"),
        },
    )

    # 6: Unreferenced orphan package
    _write_var_archive(
        addon_dir / "StudioEpsilon.UnusedGrid.1.var",
        creator="StudioEpsilon",
        package_name="UnusedGrid",
        extra_files={"Custom/Textures/grid_sample.png": small_grid},
    )

    # Loose scene with outdated version refs (.2 -> remappable to .3 and .5)
    sample_scene = {
        "setUnlistedParamsToDefault": "true",
        "atoms": [
            {
                "id": "StudioBackdrop",
                "type": "CustomUnityAsset",
                "storables": [
                    {
                        "id": "asset",
                        "assetUrl": "StudioAlpha.LightRig.2:/Custom/Textures/light_panel.png",
                        "floorTexture": "StudioBeta.StageProps.4:/Custom/Textures/stage_floor_albedo.png",
                    }
                ],
            }
        ],
    }
    scene_file = scenes_dir / "benchmark_stage.json"
    scene_file.write_text(json.dumps(sample_scene, indent=2) + "\n", encoding="utf-8")

    return {
        "sandbox_dir": str(sandbox_root),
        "created_vars": 6,
        "sample_scene": str(scene_file),
    }
