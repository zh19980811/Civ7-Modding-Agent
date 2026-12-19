"""Run with the embedded Python in a test extraction. All writes use fixtures."""

import json
import tempfile
import tomllib
from pathlib import Path
from unittest.mock import patch

import configure as c

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    paths = {
        n: root / (n + ".test")
        for n in ("codex", "claude", "cursor", "cline", "cli", "json")
    }
    original = b'# keep\n[mcp_servers.sample]\ncommand="xyz"\n'
    paths["codex"].write_bytes(original)
    for name in list(paths)[1:-1]:
        paths[name].write_text('{"other":42,"mcpServers":{"old":{"command":"xyz"}}}')
    cmd = root / "Civ7ModdingAgent/v020-example/python.exe"
    c.configure(paths, list(paths), cmd, False, None)
    first = {n: p.read_bytes() for n, p in paths.items()}
    assert (
        tomllib.loads(first["codex"].decode())["mcp_servers"]["sample"]["command"]
        == "xyz"
    )
    assert b"# keep" in first["codex"]
    assert next(root.glob("codex.test.*.bak")).read_bytes() == original
    for n in list(paths)[1:-1]:
        doc = json.loads(first[n])
        assert doc["other"] == 42 and doc["mcpServers"]["old"]["command"] == "xyz"
    c.configure(paths, list(paths), cmd, False, None)
    assert len(list(root.glob("*.bak"))) == 5
    saved = c.replace

    def fail(path, data):
        if path == paths["cli"]:
            raise PermissionError("test rollback")
        saved(path, data)

    with patch.object(c, "replace", fail):
        try:
            c.configure(paths, list(paths), cmd, True, root / "Single")
        except PermissionError:
            pass
        else:
            raise AssertionError()
    assert first == {n: p.read_bytes() for n, p in paths.items()}
    c.configure(paths, list(paths), cmd, True, root / "Single")
    assert (
        tomllib.loads(paths["codex"].read_text())["mcp_servers"][c.KEY]["env"][
            "CIV7_ENABLE_LIVE"
        ]
        == "1"
    )
    for invalid in (
        b'{"mcpServers":{"civ7-agent":{"command":"other"}}}',
        b'{"x":1,"x":2}',
        b"{",
    ):
        try:
            c.merge(invalid, "claude", cmd, False, None)
        except ValueError:
            pass
        else:
            raise AssertionError()
    print(
        "PASS configuration, backup, repeat installation, rollback and conflict checks"
    )
