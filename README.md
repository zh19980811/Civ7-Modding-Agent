# Civ7 Modding Agent

Unofficial local MCP server for Civilization VII mod authors on Windows and Steam. Search your installed game scripts, inspect local mods, and optionally test wonder registration in a fresh game. Works over standard input/output. No model API key belongs in this server.

**中文** · 这是本地 MCP 服务，默认只读。可以用 Codex，也可以在 Cline 中选择 DeepSeek。先按下方步骤安装，再让助手调用 `civ7_status` 检查路径。订阅创意工坊模组不会自动安装本工具。请勿上传本机索引、存档或日志。

## Windows x64 · 一键安装

[Download the Windows installer / 下载安装器](https://github.com/zh19980811/Civ7-Modding-Agent/releases/latest/download/Civ7-Modding-Agent-Setup-x64.exe) · [SHA-256](https://github.com/zh19980811/Civ7-Modding-Agent/releases/latest/download/SHA256SUMS.txt)

1. 关闭要配置的客户端。运行安装器，可多选 Codex、Cline（VS Code 默认配置或 CLI）、Cursor 和 Claude Desktop。其他客户端请选择导出 JSON。
2. 核对 Steam 游戏目录下的 `Base/modules`，留空可跳过索引。建议先用默认只读模式。勾选实机测试前请备份存档并核对路径。
3. 点击「安装并验证」。完成后重新打开客户端，新建对话并输入「调用 civ7_status 检查游戏环境」。使用 DeepSeek 时，在 Cline 内选择模型并配置密钥。
4. 不会改动已存在的同名手动配置。发生冲突时选择导出 JSON，手动合并。配置备份位于原文件旁边，可能含隐私信息，请勿上传。

The unsigned offline setup includes Python, Node.js, Acorn and the Python dependencies. Close your clients, select the targets, confirm the game directory and click **Install and verify**. Restart the clients and ask for `civ7_status`. This installs the server for the current Windows user. Client software, API keys and the game are separate. The setup checks the server over stdio before writing settings. It cannot test your model provider credentials. No admin rights or client auto-approval are requested.

- Config targets use the default user profiles. For custom profiles and other clients select **Export JSON** and merge the generated entry. JSON with comments is unsupported.
- Backups are stored beside the original files with a `.civ7-*.bak` suffix. Protect them like the original configs. Each installation uses a separate folder under `%LOCALAPPDATA%/Civ7ModdingAgent`. Old installations and test backups remain available.
- To remove the integration, close the clients, remove only the `civ7-agent` entry from each client and restart it. Preserve any saves before removing unused installation folders. Re-run setup to rebuild the index or change test permissions.
- [Build the installer and inspect configuration paths](installer/README.md)

## Install from source

Use Python 3.11+ and Git. Node.js 22+ is needed for script indexing. In PowerShell, choose a writable directory outside the game's Mods folder.

```powershell
git clone https://github.com/zh19980811/Civ7-Modding-Agent.git
Set-Location Civ7-Modding-Agent
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --ignore-scripts
node scan.cjs "C:\Program Files (x86)\Steam\steamapps\common\Sid Meier's Civilization VII\Base\modules"
.\.venv\Scripts\python.exe smoke.py
```

Substitute your actual Python version and Steam library path. Rerun the scanner after game updates and restart your MCP client. The smoke test checks the stdio connection and tool visibility without starting a game. The generated index contains local source snippets and paths. A model provider may receive snippets or filenames returned to your client. Review tool approvals before sharing data.

## Connect one client

### Codex CLI

From the cloned directory run the following, then start a new session and check `/mcp`.

```powershell
codex mcp add civ7-agent -- "$PWD\.venv\Scripts\python.exe" -I -B "$PWD\server.py"
```

### Cline with DeepSeek or another MCP host

[Select DeepSeek in Cline](https://docs.cline.bot/provider-config/deepseek) and configure the API key there. [Add a local stdio server](https://docs.cline.bot/mcp/configuring-mcp-servers) using the command and arguments below. Merge this entry into your existing configuration and replace both paths. A model API needs a host to run local tools.

```json
{
  "mcpServers": {
    "civ7-agent": {
      "command": "C:/Tools/Civ7-Modding-Agent/.venv/Scripts/python.exe",
      "args": ["-I", "-B", "C:/Tools/Civ7-Modding-Agent/server.py"]
    }
  }
}
```

Try asking the assistant to run `civ7_status`, list `civ7_mods`, search for `WonderCompleted` with `civ7_js_search`, and show the relevant lines using `civ7_js_context`. Search results are static references, including local helpers. Availability in a running game varies by context. `civ7_results` reads the most recent test.

## Optional live testing · 实机测试

**先手动备份存档并关闭游戏。** 启用后会写入临时模组、启动单人局、轮换自动存档并请求退出游戏。请勿在测试期间操作游戏。若游戏异常退出，确认临时模组已移除并核对存档备份。巴别塔模式只测试加速条件下的奖励。

Keep a separate backup. Use an idle Steam session with the game closed and the target mod enabled. Live mode changes game setup, can rotate autosaves and may affect Steam Cloud. Check the paths and make sure you already have a single-player autosave. Configure these environment variables in the **server's** client settings, then reconnect.

| Variable | Meaning |
| --- | --- |
| CIV7_ENABLE_LIVE | Set to 1 to expose the launch tool. Omit for read-only use. |
| CIV7_STEAM | Optional absolute Steam.exe path. Defaults to the Windows Steam registry entry. |
| CIV7_HOME | Optional absolute path to the game user directory containing Mods and Logs. |
| CIV7_SAVES | Absolute path ending in Saves/Single. Set this explicitly for redirected Documents folders. |

Ask for `civ7_start_test` with an age (AGE_ANTIQUITY, AGE_EXPLORATION or AGE_MODERN), a list of 1–32 WONDER_* IDs in `types`, and `confirm=true` only after reviewing the request. Poll `civ7_results` until the worker ends. Inspect observations, exited, restored and exit_code. Each run starts a separate game. Registration alone does not prove reward delivery.

Optional example with the separately installed Tower of Babel mod

```json
{"age":"AGE_ANTIQUITY","types":["WONDER_ZH_BABEL"],"babel":true,"confirm":true}
```

This mode temporarily removes the civic unlock and sets production cost to 1. It tries to found a capital and build on a legal tile, then starts autoplay for up to 12 turns. Compare the settler count and settlement cap before and after the matching wonder event. Terrain or other mods may prevent completion.

The worker stores backups of auto and quick under runs/<token> and attempts to restore auto after a verified exit. It archives rotated saves under Civ7WonderQA beside Saves. If interrupted, close the game, inspect live.log and runs, check Mods/a-wonder-qa-temporary before restarting, and recover from your backup if needed. Never commit these artifacts. No Steam Workshop publishing, credentials, game binaries or game assets are bundled.
