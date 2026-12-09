"""FastAPI local backend and WebUI server for VaM Vault Doctor (127.0.0.1:17430)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from doctor import __version__
from doctor.config import (
    HUB_API_URL,
    HUB_BOT_USERNAME,
    LOCAL_WEBUI_HOST,
    LOCAL_WEBUI_PORT,
    SKUS,
    AppSettings,
    load_settings,
    save_settings,
)
from doctor.demo_sandbox import create_demo_sandbox
from doctor.dependency_remapper import analyze_scene_dependencies, remap_scene_dependencies
from doctor.licensing import ProLicenseRequiredError, require_pro_license, verify_vam_license
from doctor.plugin_installer import (
    get_plugin_status,
    install_frameguard_plugin,
    uninstall_frameguard_plugin,
)
from doctor.quarantine import list_rollback_batches, quarantine_vars, rollback_batch
from doctor.texture_optimizer import audit_vram_bloat, optimize_var_textures
from doctor.var_scanner import resolve_vam_root, scan_vam_library

UI_DIR = Path(__file__).resolve().parent / "ui"
_ALLOWED_LOCAL_ORIGINS = {
    f"http://{LOCAL_WEBUI_HOST}:{LOCAL_WEBUI_PORT}",
    f"http://localhost:{LOCAL_WEBUI_PORT}",
    "http://testserver",
}


class LocalOriginCSRFMiddleware:
    """Pure ASGI guard blocking cross-origin browser POST/PUT/DELETE requests to localhost API."""

    def __init__(self, asgi_app: Any) -> None:
        self.app = asgi_app

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") == "http" and scope.get("method", "").upper() in ("POST", "PUT", "PATCH", "DELETE"):
            origin = ""
            for k, v in scope.get("headers") or ():
                if k.lower() == b"origin":
                    origin = v.decode("latin1").strip().rstrip("/")
                    break
            if origin and origin.lower() not in _ALLOWED_LOCAL_ORIGINS:
                resp = JSONResponse(
                    {"detail": "Cross-origin requests to local VaM Vault Doctor API are forbidden."},
                    status_code=403,
                )
                await resp(scope, receive, send)
                return
        await self.app(scope, receive, send)


app = FastAPI(
    title="VaM Vault Doctor & FrameGuard",
    version=__version__,
    description="Library Integrity, .VAR Dependency Resolver, VRAM Texture Optimizer & VR Frame Profiler",
)
app.add_middleware(LocalOriginCSRFMiddleware)

if UI_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(UI_DIR)), name="static")


class SettingsUpdateRequest(BaseModel):
    vam_dir: str | None = None
    texture_max_dim: int | None = None
    safe_normals: bool | None = None
    language: str | None = None


class LicenseActivateRequest(BaseModel):
    license_key: str = ""


class ScanRequest(BaseModel):
    vam_dir: str | None = None
    max_dim_threshold: int = 2048
    target_mode: str = "installed_latest"


class QuarantineRequest(BaseModel):
    vam_dir: str | None = None
    rel_paths: list[str] = Field(default_factory=list)
    reason: str = "duplicate_or_orphan"


class SceneRemapRequest(BaseModel):
    vam_dir: str | None = None
    scene_rel_paths: list[str] | None = None
    target_mode: str = "installed_latest"


class VramOptimizeRequest(BaseModel):
    vam_dir: str | None = None
    rel_paths: list[str] = Field(default_factory=list)
    max_dim: int = 2048
    safe_normals: bool = True


class RollbackRequest(BaseModel):
    vam_dir: str | None = None
    batch_id: str


class PluginActionRequest(BaseModel):
    vam_dir: str | None = None


class CheckoutRequest(BaseModel):
    sku: str = "vam_pro"
    provider: str = "lava"
    email: str | None = None


def _resolve_vam_dir(requested: str | None) -> str:
    settings = load_settings()
    target = (requested or settings.vam_dir or "").strip()
    if not target:
        raise HTTPException(status_code=400, detail="VaM directory is not set. Select a folder or create the Demo Sandbox.")
    return target


def _enforce_pro() -> dict[str, Any]:
    settings = load_settings()
    try:
        res = require_pro_license(settings.license_key)
    except ProLicenseRequiredError as exc:
        raise HTTPException(status_code=402, detail=f"Pro license required: {exc}") from exc
    return res.to_dict()


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(UI_DIR / "index.html")


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return {
        "status": "ok",
        "version": __version__,
        "host": LOCAL_WEBUI_HOST,
        "port": LOCAL_WEBUI_PORT,
        "hub_api_url": HUB_API_URL,
        "hub_bot_username": HUB_BOT_USERNAME,
        "bot_buy_url": f"https://t.me/{HUB_BOT_USERNAME}?start=buy_vam_pro",
        "skus": list(SKUS),
    }


@app.get("/api/settings")
def api_get_settings() -> dict[str, Any]:
    s = load_settings()
    lic = verify_vam_license(s.license_key)
    plugin_stat = get_plugin_status(s.vam_dir) if s.vam_dir and Path(s.vam_dir).is_dir() else None
    return {
        "settings": {
            "vam_dir": s.vam_dir,
            "has_license_key": bool(s.license_key),
            "texture_max_dim": s.texture_max_dim,
            "safe_normals": s.safe_normals,
            "language": s.language,
        },
        "license": lic.to_dict(),
        "plugin": plugin_stat,
        "bot_buy_url": f"https://t.me/{HUB_BOT_USERNAME}?start=buy_vam_pro",
        "hub_api_url": HUB_API_URL,
    }


@app.post("/api/settings")
def api_update_settings(req: SettingsUpdateRequest) -> dict[str, Any]:
    cur = load_settings()
    updated = AppSettings(
        vam_dir=req.vam_dir if req.vam_dir is not None else cur.vam_dir,
        license_key=cur.license_key,
        texture_max_dim=req.texture_max_dim if req.texture_max_dim is not None else cur.texture_max_dim,
        safe_normals=req.safe_normals if req.safe_normals is not None else cur.safe_normals,
        language=req.language if req.language is not None else cur.language,
    )
    save_settings(updated)
    return api_get_settings()


@app.post("/api/license/activate")
def api_activate_license(req: LicenseActivateRequest) -> dict[str, Any]:
    cur = load_settings()
    raw_key = req.license_key.strip()
    if not raw_key:
        save_settings(AppSettings(
            vam_dir=cur.vam_dir,
            license_key="",
            texture_max_dim=cur.texture_max_dim,
            safe_normals=cur.safe_normals,
            language=cur.language,
        ))
        return {"activated": False, "license": verify_vam_license("").to_dict()}

    result = verify_vam_license(raw_key)
    if not result.valid:
        raise HTTPException(status_code=400, detail=result.reason or "Invalid license key")

    save_settings(AppSettings(
        vam_dir=cur.vam_dir,
        license_key=raw_key,
        texture_max_dim=cur.texture_max_dim,
        safe_normals=cur.safe_normals,
        language=cur.language,
    ))
    return {"activated": True, "license": result.to_dict()}


@app.post("/api/demo-sandbox")
def api_create_demo_sandbox() -> dict[str, Any]:
    created = create_demo_sandbox()
    cur = load_settings()
    save_settings(AppSettings(
        vam_dir=created["sandbox_dir"],
        license_key=cur.license_key,
        texture_max_dim=cur.texture_max_dim,
        safe_normals=cur.safe_normals,
        language=cur.language,
    ))
    return created


@app.post("/api/scan")
def api_scan_library(req: ScanRequest) -> dict[str, Any]:
    vam_dir = _resolve_vam_dir(req.vam_dir)
    try:
        lib = scan_vam_library(vam_dir)
        scenes = analyze_scene_dependencies(vam_dir, target_mode=req.target_mode, library_scan=lib)
        vram = audit_vram_bloat(vam_dir, max_dim_threshold=req.max_dim_threshold)
        plugin = get_plugin_status(vam_dir)
        backups = list_rollback_batches(vam_dir)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "library": lib,
        "scenes": scenes,
        "vram": vram,
        "plugin": plugin,
        "backups": backups,
    }


@app.post("/api/pro/quarantine")
def api_pro_quarantine(req: QuarantineRequest) -> dict[str, Any]:
    _enforce_pro()
    vam_dir = _resolve_vam_dir(req.vam_dir)
    if not req.rel_paths:
        raise HTTPException(status_code=400, detail="No .var paths selected for quarantine.")
    try:
        return quarantine_vars(vam_dir, req.rel_paths, reason=req.reason)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/pro/remap-scenes")
def api_pro_remap_scenes(req: SceneRemapRequest) -> dict[str, Any]:
    _enforce_pro()
    vam_dir = _resolve_vam_dir(req.vam_dir)
    try:
        return remap_scene_dependencies(
            vam_dir,
            scene_rel_paths=req.scene_rel_paths,
            target_mode=req.target_mode,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/pro/optimize-vram")
def api_pro_optimize_vram(req: VramOptimizeRequest) -> dict[str, Any]:
    _enforce_pro()
    vam_dir = _resolve_vam_dir(req.vam_dir)
    if not req.rel_paths:
        raise HTTPException(status_code=400, detail="No .var paths selected for VRAM optimization.")
    try:
        return optimize_var_textures(
            vam_dir,
            req.rel_paths,
            max_dim=req.max_dim,
            safe_normals=req.safe_normals,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/backups")
def api_list_backups(vam_dir: str | None = None) -> dict[str, Any]:
    target = _resolve_vam_dir(vam_dir)
    return {"backups": list_rollback_batches(target)}


@app.post("/api/rollback")
def api_rollback(req: RollbackRequest) -> dict[str, Any]:
    vam_dir = _resolve_vam_dir(req.vam_dir)
    try:
        return rollback_batch(vam_dir, req.batch_id)
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/plugin/install")
def api_plugin_install(req: PluginActionRequest) -> dict[str, Any]:
    vam_dir = _resolve_vam_dir(req.vam_dir)
    try:
        return install_frameguard_plugin(vam_dir)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/plugin/uninstall")
def api_plugin_uninstall(req: PluginActionRequest) -> dict[str, Any]:
    vam_dir = _resolve_vam_dir(req.vam_dir)
    return uninstall_frameguard_plugin(vam_dir)


@app.post("/api/checkout")
def api_create_checkout(req: CheckoutRequest) -> dict[str, Any]:
    if req.sku not in SKUS:
        raise HTTPException(status_code=400, detail=f"Unsupported SKU: {req.sku}")
    if req.provider not in ("lava", "robokassa"):
        raise HTTPException(status_code=400, detail=f"Unsupported provider: {req.provider}")
    payload: dict[str, Any] = {"sku": req.sku, "provider": req.provider}
    if req.email and req.email.strip():
        payload["email"] = req.email.strip()
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(f"{HUB_API_URL}/api/v1/checkout", json=payload)
            if resp.status_code >= 400:
                raise HTTPException(status_code=502, detail=f"Checkout hub returned HTTP {resp.status_code}")
            return resp.json()
    except HTTPException:
        raise
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach checkout hub: {exc}") from exc
