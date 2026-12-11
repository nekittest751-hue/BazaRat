from __future__ import annotations

import asyncio
import os
import subprocess

CREATE_NO_WINDOW = 0x08000000
FLUSH_AT = 512


async def run(args: dict, emit) -> dict:
    line = args.get("command") or ""
    shell = (args.get("shell") or "cmd").lower()
    timeout = float(args.get("timeout") or 120)
    cwd = args.get("cwd") or None

    if shell == "powershell":
        argv = ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", line]
    else:
        argv = ["cmd.exe", "/d", "/c", line]

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    proc = await asyncio.create_subprocess_exec(
        *argv,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        stdin=asyncio.subprocess.PIPE,
        cwd=cwd,
        env=env,
        creationflags=CREATE_NO_WINDOW,
    )

    buffer: list[str] = []
    total = 0
    started = asyncio.get_running_loop().time()

    async def pump() -> None:
        nonlocal total
        assert proc.stdout is not None
        pending = ""
        async for raw in proc.stdout:
            text = raw.decode("utf-8", "replace").replace("\r\n", "\n")
            buffer.append(text)
            pending += text
            total += len(text)
            if len(pending) >= FLUSH_AT:
                await emit(pending)
                pending = ""
        if pending:
            await emit(pending)

    try:
        await asyncio.wait_for(pump(), timeout)
        code = await proc.wait()
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        code = -1
        await emit("\n[!] timeout, process killed\n")

    duration = int((asyncio.get_running_loop().time() - started) * 1000)
    return {
        "output": "".join(buffer)[-262_144:],
        "exit_code": code,
        "duration_ms": duration,
        "cwd": cwd or os.getcwd(),
    }
