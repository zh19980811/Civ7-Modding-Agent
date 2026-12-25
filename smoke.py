"""Exercise the stdio boundary without starting the game."""

import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(live):
    params = StdioServerParameters(
        command=sys.executable,
        args=["-I", "-B", str(Path(__file__).resolve().with_name("server.py"))],
        env={
            "CIV7_ENABLE_LIVE": str(int(live)),
            "CIV7_ENABLE_WORKSHOP_WRITE": str(int(live)),
        },
    )
    async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
        await client.initialize()
        names = {t.name for t in (await client.list_tools()).tools}
        assert ("civ7_start_test" in names) == (live and os.name == "nt")
        assert "workshop_locales_preview" in names
        assert ("workshop_locales_update" in names) == (live and os.name == "nt")
        for name in ("civ7_status", "civ7_results", "civ7_mods"):
            result = await client.call_tool(name, {})
            assert not result.isError, result.content
        if Path(__file__).with_name("index.json").exists():
            hit = await client.call_tool(
                "civ7_js_search",
                {"query": "requestConstructible", "area": "automation"},
            )
            row = hit.structuredContent["matches"][0]
            src = await client.call_tool(
                "civ7_js_context", {"file": row["file"], "line": row["line"]}
            )
            assert "requestConstructible" in str(src.structuredContent)
            assert (
                await client.call_tool(
                    "civ7_js_context", {"file": "../server.py", "line": 1}
                )
            ).isError
        print("PASS", sorted(names))


if __name__ == "__main__":
    asyncio.run(check(False))
    asyncio.run(check(True))
