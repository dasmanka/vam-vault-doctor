"""Offline Ed25519 license verifier for VaM Vault Doctor.

Byte-compatible with `syndicate_core_hub/app/core/licensing.py`:
- Key format: `VAM-{BASE32_NO_PAD(canonical_json)}.{BASE32_NO_PAD(64B_sig)}`
- Canonical JSON: `json.dumps({"app":"vam","exp":...,"iat":...,"tier":...,"uid":...},
  separators=(",", ":"), sort_keys=True).encode("utf-8")`
- Strictly requires `prefix == "VAM"` and `payload["app"] == "vam"`.
"""

from __future__ import annotations

import base64
import binascii
import json
import time
from dataclasses import dataclass
from typing import Any

from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

from doctor.config import (
    HUB_ED25519_PUBLIC_KEY_B64,
    LICENSE_APP_ID,
    LICENSE_PREFIX,
)


class ProLicenseRequiredError(PermissionError):
    """Raised when a Pro-only action is invoked without a valid VAM Pro key."""


@dataclass(frozen=True, slots=True)
class LicenseVerificationResult:
    valid: bool
    is_pro: bool
    tier: str
    uid: str | None = None
    exp: int | None = None
    iat: int | None = None
    payload: dict[str, Any] | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "is_pro": self.is_pro,
            "tier": self.tier,
            "uid": self.uid,
            "exp": self.exp,
            "iat": self.iat,
            "reason": self.reason,
        }


def _decode_b64_32(value: str, label: str) -> bytes:
    try:
        raw = base64.b64decode(value.strip(), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"Invalid Base64 for {label}") from exc
    if len(raw) != 32:
        raise ValueError(f"{label} must decode to exactly 32 bytes, got {len(raw)}")
    return raw


def _b32_decode_nopad(data: str) -> bytes:
    pad = "=" * ((8 - len(data) % 8) % 8)
    return base64.b32decode(data + pad, casefold=False)


def verify_vam_license(
    key_str: str,
    *,
    public_key_b64: str | None = None,
    now_ts: int | None = None,
) -> LicenseVerificationResult:
    """Verify a `VAM-...` Ed25519 license key completely offline."""
    if not key_str or not key_str.strip():
        return LicenseVerificationResult(False, False, "free", reason="No license key provided")

    effective_pub = HUB_ED25519_PUBLIC_KEY_B64 if public_key_b64 is None else public_key_b64
    try:
        pub_bytes = _decode_b64_32(effective_pub, "HUB_ED25519_PUBLIC_KEY_B64")
    except ValueError as exc:
        return LicenseVerificationResult(False, False, "free", reason=str(exc))

    normalized = "".join(key_str.split()).upper()
    if "-" not in normalized:
        return LicenseVerificationResult(False, False, "free", reason="Missing prefix separator '-'")

    prefix, body = normalized.split("-", 1)
    if prefix != LICENSE_PREFIX:
        return LicenseVerificationResult(
            False, False, "free",
            reason=f"Prefix mismatch: expected {LICENSE_PREFIX}, got {prefix}",
        )

    parts = body.split(".")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return LicenseVerificationResult(
            False, False, "free", reason="Malformed payload.signature structure"
        )

    try:
        payload_bytes = _b32_decode_nopad(parts[0])
        sig_bytes = _b32_decode_nopad(parts[1])
    except (binascii.Error, ValueError):
        return LicenseVerificationResult(False, False, "free", reason="Invalid Base32 encoding")

    if len(sig_bytes) != 64:
        return LicenseVerificationResult(
            False, False, "free", reason=f"Invalid signature length: {len(sig_bytes)}"
        )

    try:
        VerifyKey(pub_bytes).verify(payload_bytes, sig_bytes)
    except (BadSignatureError, ValueError):
        return LicenseVerificationResult(False, False, "free", reason="Invalid Ed25519 signature")

    try:
        data = json.loads(payload_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return LicenseVerificationResult(False, False, "free", reason="Invalid JSON payload")

    if not isinstance(data, dict):
        return LicenseVerificationResult(False, False, "free", reason="Payload is not a JSON object")

    if data.get("app") != LICENSE_APP_ID:
        return LicenseVerificationResult(
            False, False, "free",
            reason=f"Payload app mismatch: expected {LICENSE_APP_ID}, got {data.get('app')}",
        )

    try:
        exp_val = int(data["exp"])
    except (KeyError, TypeError, ValueError):
        return LicenseVerificationResult(False, False, "free", reason="Missing or invalid 'exp' field")

    check_now = int(now_ts if now_ts is not None else time.time())
    if exp_val != 0 and exp_val < check_now:
        return LicenseVerificationResult(
            False, False, "free",
            uid=str(data.get("uid", "")) or None, exp=exp_val,
            payload=data, reason="License expired",
        )

    tier = str(data.get("tier") or "pro").strip() or "pro"
    iat_raw = data.get("iat")
    iat_val = int(iat_raw) if isinstance(iat_raw, (int, float)) else None
    return LicenseVerificationResult(
        valid=True,
        is_pro=True,
        tier=tier,
        uid=str(data.get("uid", "")) or None,
        exp=exp_val,
        iat=iat_val,
        payload=data,
        reason=None,
    )


def require_pro_license(
    key_str: str,
    *,
    public_key_b64: str | None = None,
    now_ts: int | None = None,
) -> LicenseVerificationResult:
    result = verify_vam_license(key_str, public_key_b64=public_key_b64, now_ts=now_ts)
    if not result.is_pro:
        raise ProLicenseRequiredError(result.reason or "Valid VAM Pro license is required")
    return result
