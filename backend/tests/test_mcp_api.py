
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_disallowed_mcp_tool_is_rejected():
    response = client.post(
        "/mcp/execute",
        json={
            "tool_name": "delete_everything",
            "arguments": {},
        },
    )

    assert response.status_code == 400
    assert "not allowed" in response.json()["detail"]


def test_ping_tool_is_allowed(monkeypatch):
    async def fake_call_mcp_tool(tool_name, arguments):
        return {
            "tool": tool_name,
            "is_error": False,
            "content": [
                {
                    "type": "text",
                    "text": "MCP server is healthy",
                }
            ],
        }

    monkeypatch.setattr(
        "app.main.call_mcp_tool",
        fake_call_mcp_tool,
    )

    response = client.post(
        "/mcp/execute",
        json={
            "tool_name": "ping",
            "arguments": {},
        },
    )

    assert response.status_code == 200
    assert response.json()["tool"] == "ping"
    assert response.json()["is_error"] is False
