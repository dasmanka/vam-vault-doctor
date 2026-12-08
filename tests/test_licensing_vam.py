"""Tests for offline Ed25519 VAM-... licensing and Free vs Pro gating."""

from __future__ import annotations

import base64
import json
import time

import pytest
from nacl.signing import SigningKey

from doctor.licensing import (
    ProLicenseRequiredError,
    require_pro_license,
    verify_vam_license,
)


def _b32_nopad(raw: bytes) -> str:
    return base64.b32encode(raw).decode("ascii").rstrip("=")


def _sign_key(
    signing_key: SigningKey,
    *,
    prefix: str = "VAM",
    app: str = "vam",
    tier: str = "pro_lifetime",
    uid: str = "user_42",
    exp: int = 0,
    iat: int | None = None,
) -> str:
    payload = {
        "app": app,
        "exp": exp,
        "iat": int(iat if iat is not None else time.time()),
        "tier": tier,
        "uid": uid,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    sig_bytes = signing_key.sign(payload_bytes).signature
    return f"{prefix}-{_b32_nopad(payload_bytes)}.{_b32_nopad(sig_bytes)}"


@pytest.fixture()
def keypair() -> tuple[SigningKey, str]:
    sk = SigningKey.generate()
    pub_b64 = base64.b64encode(bytes(sk.verify_key)).decode("ascii")
    return sk, pub_b64


def test_valid_vam_lifetime_key_passes(keypair: tuple[SigningKey, str]) -> None:
    sk, pub_b64 = keypair
    key = _sign_key(sk, prefix="VAM", app="vam", tier="vam_pro_eb", uid="1001", exp=0)

    res = verify_vam_license(key, public_key_b64=pub_b64)
    assert res.valid is True
    assert res.is_pro is True
    assert res.tier == "vam_pro_eb"
    assert res.uid == "1001"
    assert res.exp == 0
    assert res.reason is None


def test_valid_key_with_whitespace_and_lowercase_normalizes(keypair: tuple[SigningKey, str]) -> None:
    sk, pub_b64 = keypair
    key = _sign_key(sk)
    spaced = f"  {key.lower()[:12]} \n {key.lower()[12:]}  "
    res = verify_vam_license(spaced, public_key_b64=pub_b64)
    assert res.valid is True
    assert res.is_pro is True


@pytest.mark.parametrize(
    ("prefix", "app"),
    [
        ("V2O", "v2o"),
        ("VNV", "vnvox"),
        ("MIDI", "midi"),
    ],
)
def test_other_product_keys_rejected(keypair: tuple[SigningKey, str], prefix: str, app: str) -> None:
    sk, pub_b64 = keypair
    other_key = _sign_key(sk, prefix=prefix, app=app)
    res = verify_vam_license(other_key, public_key_b64=pub_b64)
    assert res.valid is False
    assert res.is_pro is False
    assert "Prefix mismatch" in (res.reason or "")


def test_vam_prefix_with_foreign_app_payload_rejected(keypair: tuple[SigningKey, str]) -> None:
    sk, pub_b64 = keypair
    spoofed = _sign_key(sk, prefix="VAM", app="vnvox")
    res = verify_vam_license(spoofed, public_key_b64=pub_b64)
    assert res.valid is False
    assert res.is_pro is False
    assert "Payload app mismatch" in (res.reason or "")


def test_forged_signature_and_wrong_pubkey_rejected(keypair: tuple[SigningKey, str]) -> None:
    sk, pub_b64 = keypair
    key = _sign_key(sk)
    # Flip last character of signature
    tampered = key[:-1] + ("A" if key[-1] != "A" else "B")
    res = verify_vam_license(tampered, public_key_b64=pub_b64)
    assert res.valid is False
    assert res.is_pro is False

    # Key signed by another private key fails verification against expected public key
    other_sk = SigningKey.generate()
    foreign_signed = _sign_key(other_sk)
    res2 = verify_vam_license(foreign_signed, public_key_b64=pub_b64)
    assert res2.valid is False
    assert res2.is_pro is False


def test_expired_key_rejected_and_free_vs_pro_gate(keypair: tuple[SigningKey, str]) -> None:
    sk, pub_b64 = keypair
    expired_key = _sign_key(sk, exp=1700000000)
    res = verify_vam_license(expired_key, public_key_b64=pub_b64, now_ts=1800000000)
    assert res.valid is False
    assert res.is_pro is False
    assert res.reason == "License expired"

    with pytest.raises(ProLicenseRequiredError):
        require_pro_license("", public_key_b64=pub_b64)

    valid_key = _sign_key(sk, exp=1900000000)
    ok = require_pro_license(valid_key, public_key_b64=pub_b64, now_ts=1800000000)
    assert ok.is_pro is True
