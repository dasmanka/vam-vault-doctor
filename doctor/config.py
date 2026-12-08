"""Local configuration and settings persistence for VaM Vault Doctor."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_SETTINGS_PATH = DATA_DIR / "settings.json"
PLUGIN_SOURCE_PATH = PROJECT_ROOT / "vam_plugin" / "FrameGuardHUD.cs"

HUB_ED25519_PUBLIC_KEY_B64 = "EO9UmJBAzhTz68U2bBJJHiUak1oZezF9KC0o89mAfx0="
HUB_API_URL = "https://hub.dasmanka.ru"
HUB_BOT_USERNAME = "dasmanka_tools_bot"
LOCAL_WEBUI_HOST = "127.0.0.1"
LOCAL_WEBUI_PORT = 17430

LICENSE_PREFIX = "VAM"
LICENSE_APP_ID = "vam"
SKUS = ("vam_pro_eb", "vam_pro")

BACKUP_DIR_NAME = "_VaMVaultDoctor_Backup"
QUARANTINE_DIR_NAME = "_VaMVaultDoctor_Quarantine"


@dataclass
class AppSettings:
    """User-editable local settings stored in data/settings.json."""

    vam_dir: str = ""
    license_key: str = ""
    texture_max_dim: int = 2048
    safe_normals: bool = True
    language: str = "en"

    def normalized(self) -> "AppSettings":
        dim = 1024 if int(self.texture_max_dim) <= 1024 else 2048
        lang = self.language if self.language in ("en", "ru") else "en"
        return AppSettings(
            vam_dir=str(self.vam_dir or "").strip(),
            license_key=str(self.license_key or "").strip(),
            texture_max_dim=dim,
            safe_normals=bool(self.safe_normals),
            language=lang,
        )


def resolve_settings_path(settings_path: Path | None = None) -> Path:
    if settings_path is not None:
        return settings_path
    env_override = os.environ.get("VAM_DOCTOR_SETTINGS_PATH", "").strip()
    if env_override:
        return Path(env_override)
    return DEFAULT_SETTINGS_PATH


def load_settings(settings_path: Path | None = None) -> AppSettings:
    path = resolve_settings_path(settings_path)
    if not path.is_file():
        return AppSettings()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return AppSettings()
        return AppSettings(
            vam_dir=str(raw.get("vam_dir", "")),
            license_key=str(raw.get("license_key", "")),
            texture_max_dim=int(raw.get("texture_max_dim", 2048)),
            safe_normals=bool(raw.get("safe_normals", True)),
            language=str(raw.get("language", "en")),
        ).normalized()
    except (OSError, ValueError, TypeError):
        return AppSettings()


def save_settings(settings: AppSettings, settings_path: Path | None = None) -> AppSettings:
    path = resolve_settings_path(settings_path)
    clean = settings.normalized()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(asdict(clean), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    tmp_path.replace(path)
    return clean
