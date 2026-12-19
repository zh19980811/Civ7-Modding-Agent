import json
import os
import subprocess
import sys
import tempfile
import tomllib
import uuid
from pathlib import Path

import tomlkit

import settings

ROOT = Path(__file__).resolve().parent
KEY = "civ7-agent"


def targets(home, app):
    return {
        "codex": Path(os.getenv("CODEX_HOME") or home / ".codex") / "config.toml",
        "claude": app / "Claude/claude_desktop_config.json",
        "cursor": home / ".cursor/mcp.json",
        "cline": app
        / "Code/User/globalStorage/saoudrizwan.claude-dev/settings/cline_mcp_settings.json",
        "cli": Path(
            os.getenv("CLINE_MCP_SETTINGS_PATH")
            or home / ".cline/data/settings/cline_mcp_settings.json"
        ),
        "json": ROOT / "mcp-import.json",
    }


def unique(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("Duplicate JSON key")
        d[k] = v
    return d


def merge(raw, kind, command, live, saves):
    text = raw.decode("utf-8-sig")
    toml = kind == "codex"
    doc = (
        tomlkit.parse(text)
        if toml
        else json.loads(text, object_pairs_hook=unique)
        if text.strip()
        else {}
    )
    group = "mcp_servers" if toml else "mcpServers"
    if not isinstance(doc, dict):
        raise ValueError("Expected an object")
    if group not in doc:
        doc[group] = {}
    table = doc[group]
    if not isinstance(table, dict):
        raise ValueError("Invalid MCP section")
    if KEY in table:
        old = table[KEY]
        if (
            not isinstance(old, dict)
            or "url" in old
            or "Civ7ModdingAgent" not in Path(old.get("command", "")).parts
        ):
            raise ValueError(
                "Existing civ7-agent entry belongs to a different installation"
            )
    else:
        table[KEY] = {}
    entry = table[KEY]
    entry["command"] = str(command)
    entry["args"] = ["-I", "-B", str(command.parent / "server.py")]
    if "env" not in entry:
        entry["env"] = {}
    entry["env"]["CIV7_ENABLE_LIVE"] = "1" if live else "0"
    if saves:
        entry["env"]["CIV7_SAVES"] = str(saves)
    if toml:
        result = tomlkit.dumps(doc)
        if tomllib.loads(result) != doc.unwrap():
            raise ValueError("TOML verification failed")
    else:
        result = json.dumps(doc, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    return result.encode("utf-8")


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def configure(paths, selected, command, live, saves):
    plan = []
    for item in selected:
        p = paths[item]
        if not p.is_absolute() or p.is_symlink():
            raise ValueError("Invalid client path")
        raw = p.read_bytes() if p.exists() else None
        try:
            new = merge(raw or b"", item, command, live, saves)
        except Exception as e:
            raise ValueError(
                "Cannot merge "
                + str(p)
                + " ("
                + type(e).__name__
                + "). Close client and check format or use JSON export."
            ) from None
        if new != raw:
            plan.append((p, raw, new))
    done = []
    try:
        for p, raw, new in plan:
            p.parent.mkdir(parents=True, exist_ok=True)
            if (p.read_bytes() if p.exists() else None) != raw:
                raise RuntimeError("Configuration changed during installation")
            if raw is not None:
                backup = p.with_name(p.name + ".civ7-" + uuid.uuid4().hex[:10] + ".bak")
                with backup.open("xb") as f:
                    f.write(raw)
            replace(p, new)
            done.append((p, raw, new))
    except Exception:
        for p, raw, new in reversed(done):
            if p.read_bytes() == new:
                if raw is None:
                    p.unlink()
                else:
                    replace(p, raw)
        raise


def main():
    selected = sys.argv[1].split(",")
    game = Path(sys.argv[2]) if sys.argv[2] != "-" else None
    live = sys.argv[3] == "1"
    saves = Path(sys.argv[4]) if sys.argv[4] != "-" else None
    if live and (
        not saves
        or saves.name.lower() != "single"
        or not (saves / "auto").is_dir()
        or not settings.steam.is_file()
    ):
        raise ValueError("Check Steam and Saves/Single/auto before enabling live mode")
    if game:
        subprocess.run(
            [str(ROOT / "node.exe"), str(ROOT / "scan.cjs"), str(game)],
            check=True,
            cwd=ROOT,
            timeout=180,
            stdout=subprocess.DEVNULL,
        )
        data = json.loads((ROOT / "index.json").read_bytes())
        if not data["rows"]:
            raise RuntimeError("Empty index")
        print("JS", data["meta"]["files"], "errors", len(data["meta"]["errors"]))
    subprocess.run(
        [sys.executable, "-I", "-B", str(ROOT / "probe.py")],
        check=True,
        cwd=ROOT,
        timeout=90,
    )
    paths = targets(Path.home(), Path(os.environ["APPDATA"]))
    configure(paths, selected, Path(sys.executable), live, saves)
    for item in selected:
        print(paths[item])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    sys.stderr.reconfigure(encoding="utf8")
    try:
        main()
    except Exception as e:
        print(type(e).__name__, str(e))
        sys.exit(1)
