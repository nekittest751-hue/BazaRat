from __future__ import annotations

import ctypes
import getpass
import hashlib
import os
import platform
import socket
import uuid

import winreg

VERSION = "1.0.0"


def _machine_guid() -> str:
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Cryptography",
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as key:
            return str(winreg.QueryValueEx(key, "MachineGuid")[0])
    except OSError:
        return ""


def hwid() -> str:
    parts = [
        _machine_guid(),
        os.environ.get("COMPUTERNAME", ""),
        platform.machine(),
        str(uuid.getnode()),
    ]
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def collect() -> dict:
    return {
        "hwid": hwid(),
        "hostname": socket.gethostname(),
        "username": getpass.getuser(),
        "os": platform.system(),
        "os_version": f"{platform.release()} {platform.version()}",
        "arch": platform.machine(),
        "privileges": "admin" if is_admin() else "user",
        "agent_version": VERSION,
    }


def metrics() -> dict:
    try:
        import psutil  # type: ignore

        return {"load": psutil.cpu_percent(interval=None), "ram_free_mb": psutil.virtual_memory().available // 1048576}
    except Exception:
        return {}
