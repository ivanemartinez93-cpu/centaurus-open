"""Optional protocol check using an independently installed official MCP SDK."""
import argparse
import asyncio
import json
import sys
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(server):
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=15)) as client:
            handshake = await client.initialize()
            tools = await client.list_tools()
            assert {item.name for item in tools.tools} == {"list_skills", "route_task"}
            result = await client.call_tool("route_task", {"task": "auditoría de seguridad", "limit": 1})
            assert not result.isError
            assert json.loads(result.content[0].text)[0]["id"] == "security-review"
            print(f"MCP {handshake.protocolVersion}: discovery and route_task passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--executable", help="Full path to the installed centaurus command")
    args = parser.parse_args()
    server = (StdioServerParameters(command=args.executable, args=["mcp"]) if args.executable else
              StdioServerParameters(command=sys.executable, args=["-m", "centaurus", "mcp"]))
    asyncio.run(check(server))
