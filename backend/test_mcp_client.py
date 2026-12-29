import asyncio

from app.mcp_client import get_mcp_tools


async def main():
    tools = await get_mcp_tools()

    print("Available MCP tools:")

    for tool in tools:
        print(f"- {tool['name']}: {tool['description']}")


if __name__ == "__main__":
    asyncio.run(main())