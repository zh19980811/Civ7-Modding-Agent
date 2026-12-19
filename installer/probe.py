import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check():
    base = Path(__file__).resolve().parent
    params = StdioServerParameters(
        command=sys.executable,
        args=["-I", "-B", str(base / "server.py")],
        env={"CIV7_ENABLE_LIVE": "0"},
    )
    async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
        await client.initialize()
        result = await client.call_tool("civ7_status", {})
        if result.isError or result.structuredContent["live"]:
            raise RuntimeError("MCP status check failed")
        if (base / "index.json").exists():
            hit = await client.call_tool(
                "civ7_js_search", {"query": "GameInfo", "limit": 1}
            )
            if hit.isError or not hit.structuredContent["total"]:
                raise RuntimeError("Index failed")
        print("MCP OK")


asyncio.run(check())
