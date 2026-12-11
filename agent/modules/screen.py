from __future__ import annotations

import asyncio
import io

import mss
from PIL import Image


def _grab(quality: int, monitor: int) -> bytes:
    with mss.mss() as sct:
        monitors = sct.monitors
        target = monitors[monitor] if 0 <= monitor < len(monitors) else monitors[1 if len(monitors) > 1 else 0]
        shot = sct.grab(target)
        image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        if image.width > 1920:
            ratio = 1920 / image.width
            image = image.resize((1920, int(image.height * ratio)), Image.LANCZOS)
        out = io.BytesIO()
        image.save(out, format="JPEG", quality=quality, optimize=True)
        return out.getvalue()


async def capture(args: dict) -> bytes:
    quality = int(args.get("quality") or 65)
    monitor = int(args.get("monitor") or 1)
    return await asyncio.to_thread(_grab, quality, monitor)
