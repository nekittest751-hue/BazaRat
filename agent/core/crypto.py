from __future__ import annotations

import base64
import json
from pathlib import Path

import win32crypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def dpapi(blob: bytes) -> bytes:
    return win32crypt.CryptUnprotectData(blob, None, None, None, 0)[1]


def master_key(local_state: Path) -> bytes | None:
    if not local_state.exists():
        return None
    try:
        raw = json.loads(local_state.read_text(encoding="utf-8"))
        encrypted = base64.b64decode(raw["os_crypt"]["encrypted_key"])
    except (KeyError, ValueError, OSError):
        return None
    if encrypted[:5] == b"DPAPI":
        encrypted = encrypted[5:]
    try:
        return dpapi(encrypted)
    except Exception:
        return None


def decrypt_value(blob: bytes, key: bytes | None) -> str:
    if not blob:
        return ""
    if blob[:3] in (b"v10", b"v11", b"v20") and key:
        try:
            nonce, ct, tag = blob[3:15], blob[15:-16], blob[-16:]
            return AESGCM(key).decrypt(nonce, ct + tag, None).decode("utf-8", "replace")
        except Exception:
            pass
    try:
        return dpapi(blob).decode("utf-8", "replace")
    except Exception:
        return ""
