# Offline Windows setup

Build on x64 Windows with Python 3.11+, Node.js 24 and .NET Framework 4.8. Use a clean checkout. The build fetches the embeddable CPython 3.13 runtime, Windows wheels and the Node license for the local node.exe. Third-party files stay in build/ and dist/. Avoid adding personal files to build/deps.

```powershell
npm.cmd ci --ignore-scripts
python installer/build.py
python -m zipfile -e build/app.zip build/check
build/check/python.exe -I -B installer/test_config.py
```

The setup EXE accepts `--self-test` for a temporary JSON-only install. It leaves the extracted runtime and result.txt under a new Civ7QA folder in the Windows temporary directory. Exit 0 means the local MCP probe succeeded. The fixture tests use temporary settings only.

| Client | Default target |
| --- | --- |
| Codex | %USERPROFILE%/.codex/config.toml or CODEX_HOME/config.toml |
| Claude Desktop | %APPDATA%/Claude/claude_desktop_config.json |
| Cursor | %USERPROFILE%/.cursor/mcp.json |
| Cline in VS Code | %APPDATA%/Code/User/globalStorage/saoudrizwan.claude-dev/settings/cline_mcp_settings.json |
| Cline CLI | %USERPROFILE%/.cline/data/settings/cline_mcp_settings.json or CLINE_MCP_SETTINGS_PATH |
| Other hosts | mcp-import.json inside the installation folder |

The preview uses local stdio. The installer makes no changes to API provider selection, credentials or approval policies. Configuration files are parsed before any write. A merge failure stops the operation. A write failure triggers rollback for files that still match the newly written content.
