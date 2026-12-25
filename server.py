"""Civilization VII QA tools. Local stdio only."""

import json
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
import settings as cfg

mcp = FastMCP("Civ7 Modding Agent")
ro = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
process = None
lock = threading.Lock()


@mcp.tool(annotations=ro)
def civ7_status() -> dict[str, Any]:
    """Check local setup without starting the game or returning user paths."""
    return dict(
        steam=cfg.steam.is_file(),
        mods=(cfg.home / "Mods").is_dir(),
        logs=(cfg.home / "Logs").is_dir(),
        autosaves=(cfg.saves / "auto").is_dir(),
        index=(base / "index.json").is_file(),
        live=cfg.enabled,
        workshop_sdk=cfg.uploader_dir() is not None,
        workshop_write=cfg.workshop_write,
    )


@mcp.tool(annotations=ro)
def civ7_mods() -> list[str]:
    """List local Mods manifests, excluding the Steam subscription tree."""
    root = cfg.home / "Mods"
    return sorted(
        str(p.relative_to(root)) for p in root.glob("*/*.modinfo") if p.is_file()
    )[:500]


@mcp.tool(annotations=ro)
def civ7_js_search(
    query: str, area: str = "all", kind: str = "all", limit: int = 12, offset: int = 0
) -> dict[str, Any]:
    """Find static evidence in the locally built index. Use keywords such as WonderCompleted or requestConstructible."""
    import search_index

    return search_index.search(query, area, kind, limit, offset)


@mcp.tool(annotations=ro)
def civ7_js_context(file: str, line: int, radius: int = 5) -> dict[str, Any]:
    """Read a local source excerpt from a matching relative JS path and line."""
    import search_index

    return search_index.context(file, line, radius)


@mcp.tool(annotations=ro)
def civ7_results() -> dict[str, Any]:
    """Get observations from the latest test. Confirm restoration and actual rewards separately."""
    meta = max(
        (base / "runs").glob("C7QA*/run.json"),
        key=lambda p: p.stat().st_mtime,
        default=None,
    )
    active = process is not None and process.poll() is None
    status = dict(active=active, exit_code=process.poll() if process else None)
    if not meta:
        return status
    info = json.loads(meta.read_text())

    def log(name):
        p = meta.parent / (name + ".log")
        return p.read_text(encoding="utf8", errors="replace") if p.exists() else ""

    tag = meta.parent.name + " "
    return dict(
        **status,
        age=info["age"],
        babel=info["babel"],
        token=meta.parent.name,
        exited="FinalShutdown end" in log("Startup"),
        restored=(meta.parent / "restored").exists(),
        observations=[
            l.split(tag, 1)[1][:800] for l in log("UI").splitlines() if tag in l
        ][-80:],
    )


if cfg.enabled:

    @mcp.tool(
        annotations=ToolAnnotations(
            readOnlyHint=False, destructiveHint=True, openWorldHint=True
        )
    )
    def civ7_start_test(
        age: str, types: list[str], confirm: bool, babel: bool = False
    ) -> dict[str, Any]:
        """Only with explicit consent. Launch and exit a new Steam game, backing up saves. Optional accelerated Babel mode changes temporary rules and autoplays."""
        global process
        import run

        cfg.validate(age, types, babel)
        with lock:
            if (
                not confirm
                or (process and process.poll() is None)
                or run.running()
                or run.probe.exists()
            ):
                raise RuntimeError("Missing confirmation or busy")
            if not all(civ7_status()[k] for k in ("steam", "mods", "autosaves")):
                raise RuntimeError("Check paths")
            with (base / "live.log").open("wb") as out:
                process = subprocess.Popen(
                    [
                        sys.executable,
                        "-I",
                        "-B",
                        str(base / "run.py"),
                        age,
                        "babel" if babel else "normal",
                        *types,
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=out,
                    stderr=out,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            return dict(started=True, pid=process.pid)


def _workshop_locales(
    item_id,
    schinese_title,
    schinese_description,
    english_title,
    english_description,
    apply=False,
    confirm_item_id=None,
    preview_sha256=None,
):
    import subprocess

    def entry(t, d):
        return dict(title=t.strip(), description=d.replace("\r\n", "\n").strip())

    target = (
        dict(
            schinese=entry(schinese_title, schinese_description),
            english=entry(english_title, english_description),
        )
        if any(
            [schinese_title, schinese_description, english_title, english_description]
        )
        else {}
    )
    payload = dict(
        item_id=item_id,
        target=target,
        apply=apply,
        confirm_item_id=confirm_item_id,
        preview_sha256=preview_sha256,
    )
    if sys.platform != "win32":
        raise RuntimeError("Requires Windows and Steam")
    if apply and not cfg.workshop_write:
        raise PermissionError("Workshop writes disabled")
    with lock:
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(base / "workshop_locales.py")],
            input=json.dumps(payload).encode(),
            capture_output=True,
            check=False,
            timeout=420,
        )
    lines = proc.stdout.decode("utf8", "replace").splitlines()
    if proc.returncode or not lines or not lines[-1].startswith("LANG_RESULT "):
        raise ValueError(
            str([s for s in lines if s.startswith(("Backup ", "Submitted "))])
            + proc.stderr.decode("utf8", "replace")[-550:]
        )
    return json.loads(lines[-1][12:])


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=True))
def workshop_locales_preview(
    item_id: int,
    schinese_title: str = "",
    schinese_description: str = "",
    english_title: str = "",
    english_description: str = "",
) -> dict[str, Any]:
    """Read owned Civ VII Steam Workshop item in both locales. Supply all four texts to preview and obtain a hash before updating. Missing translations may fall back to English."""
    return _workshop_locales(
        item_id,
        schinese_title,
        schinese_description,
        english_title,
        english_description,
    )


if cfg.workshop_write:

    @mcp.tool(
        annotations=ToolAnnotations(
            readOnlyHint=False, destructiveHint=True, openWorldHint=True
        )
    )
    def workshop_locales_update(
        item_id: int,
        schinese_title: str,
        schinese_description: str,
        english_title: str,
        english_description: str,
        confirm_item_id: int,
        preview_sha256: str,
    ) -> dict[str, Any]:
        """Only after user authorization, submit separate schinese and english metadata to an existing owned Civ VII item. Requires matching preview and repeated item ID. Never sends files, tags or visibility. On partial failure preview again."""
        return _workshop_locales(
            item_id,
            schinese_title,
            schinese_description,
            english_title,
            english_description,
            True,
            confirm_item_id,
            preview_sha256,
        )


if __name__ == "__main__":
    mcp.run(transport="stdio")
