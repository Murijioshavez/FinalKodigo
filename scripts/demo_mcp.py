"""Imprime evidencia de MCP para dos llaves simuladas, sin guardar datos."""

import argparse
import asyncio
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def verify(url: str):
    async with streamable_http_client(url) as (reader, writer, _):
        async with ClientSession(reader, writer) as session:
            handshake = await session.initialize()
            tools = await session.list_tools()
            cases = []
            for count in (6, 8):
                result = await session.call_tool("simular_llave", {
                    "name": f"Copa de {count}",
                    "participants": [f"Jugador {index}" for index in range(1, count + 1)],
                })
                if result.isError or result.structuredContent is None:
                    raise SystemExit(f"Falló la simulación MCP con {count} jugadores.")
                data = result.structuredContent
                bracket, jira = data["agent_trace"]
                cases.append({
                    "applied_skills": data["applied_skills"],
                    "participants": count, "size": bracket["outcome"]["size"],
                    "byes": bracket["outcome"]["byes"], "eligible": jira["outcome"]["eligible"],
                    "priorities": sorted({issue["priority"] for issue in data["issues"]}),
                })
            print(json.dumps({
                "server": handshake.serverInfo.name,
                "protocol": handshake.protocolVersion,
                "tools": [tool.name for tool in tools.tools],
                "cases": cases,
            }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:8000/api/mcp")
    asyncio.run(verify(parser.parse_args().url))
