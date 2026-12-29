
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

MCP_SERVER_URL = "http://localhost:8001/mcp"


async def get_mcp_tools():
    """Connect to the MCP server and return available tools."""

    async with streamable_http_client(MCP_SERVER_URL) as (
        read_stream,
        write_stream,
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tools = await session.list_tools()

            return [
                {
                    "name": tool.name,
                    "description": tool.description,
                }
                for tool in tools.tools
            ]


async def call_mcp_tool(tool_name: str, arguments: dict | None = None):
    """Execute an MCP tool and return its result."""

    async with streamable_http_client(MCP_SERVER_URL) as (
        read_stream,
        write_stream,
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            result = await session.call_tool(
                tool_name,
                arguments=arguments or {},
            )

            return {
                "tool": tool_name,
                "is_error": result.is_error,
                "content": [
                    {
                        "type": item.type,
                        "text": item.text,
                    }
                    for item in result.content
                    if item.type == "text"
                ],
            }
