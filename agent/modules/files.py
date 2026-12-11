from __future__ import annotations

import asyncio
import os
import shutil
from pathlib import Path


def _listing(root: str) -> dict:
    path = Path(root)
    if not path.exists():
        return {"path": str(path), "entries": [], "error": "not found"}
    entries = []
    try:
        for item in sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))[:2000]:
            try:
                stat = item.stat()
                entries.append(
                    {
                        "name": item.name,
                        "path": str(item),
                        "dir": item.is_dir(),
                        "size": 0 if item.is_dir() else stat.st_size,
                        "mtime": int(stat.st_mtime),
                    }
                )
            except OSError:
                continue
    except PermissionError:
        return {"path": str(path), "entries": [], "error": "access denied"}
    return {"path": str(path), "entries": entries}


async def list_dir(args: dict) -> dict:
    return await asyncio.to_thread(_listing, args.get("path") or os.path.expanduser("~"))


async def make_dir(args: dict) -> dict:
    Path(args["path"]).mkdir(parents=True, exist_ok=True)
    return {"path": args["path"], "ok": True}


async def remove(args: dict) -> dict:
    path = Path(args["path"])
    if path.is_dir():
        await asyncio.to_thread(shutil.rmtree, path, True)
    else:
        path.unlink(missing_ok=True)
    return {"path": str(path), "ok": True}


async def rename(args: dict) -> dict:
    src = Path(args["from"])
    dst = Path(args["to"])
    await asyncio.to_thread(shutil.move, str(src), str(dst))
    return {"from": str(src), "to": str(dst), "ok": True}


def stat(path: str) -> dict:
    p = Path(path)
    st = p.stat()
    return {"path": str(p), "size": st.st_size, "mtime": int(st.st_mtime), "dir": p.is_dir()}
