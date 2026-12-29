from mcp.server import MCPServer
from tools.project_tools import PROJECT_ROOT, list_files, read_file, analyze_project,get_git_status, apply_approved_file_change
from workspace_manager import get_project_workspace
import hmac
import os
mcp = MCPServer("Engineering Workspace")
MCP_APPROVAL_TOKEN = os.getenv("MCP_APPROVAL_TOKEN")


@mcp.tool()
def ping() -> str:
    """Check whether the MCP server is running."""
    return "MCP server is healthy"

@mcp.tool()
def list_project_files(project_id: int) -> list[str]:
    """List files in the selected project's workspace."""

    try:
        workspace = get_project_workspace(project_id)
        return list_files(workspace)

    except FileNotFoundError:
        return ["Error: Project workspace not found."]

    except ValueError as exc:
        return [f"Error: {exc}"]

    except Exception:
        return ["Error: Unable to list project files."]

@mcp.tool()
def read_project_file(project_id: int, file_path: str) -> str:
    """Safely read a text file from the selected project."""

    try:
        workspace = get_project_workspace(project_id)
        content = read_file(workspace, file_path)

        return "\n".join(
            f"{line_number}: {line}"
            for line_number, line in enumerate(
                content.splitlines(), start=1
            )
        )

    except FileNotFoundError:
        return "Error: Project workspace or requested file not found."

    except PermissionError:
        return "Error: You do not have permission to access this file."

    except ValueError as exc:
        return f"Error: {exc}"

    except (UnicodeDecodeError, IsADirectoryError):
        return "Error: The requested path is not a readable text file."

    except Exception:
        return "Error: Unable to read the requested file."

@mcp.tool()
def analyze_project_structure(project_id: int) -> dict:
    """Analyze the structure and file types of the selected project."""

    try:
        workspace = get_project_workspace(project_id)
        return analyze_project(workspace)

    except FileNotFoundError:
        return {"error": "Project workspace not found."}

    except ValueError as exc:
        return {"error": str(exc)}

    except Exception:
        return {"error": "Unable to analyze project structure."}

@mcp.tool()
def git_status(project_id: int) -> dict:
    """Get Git branch and working tree status for the selected project."""

    try:
        workspace = get_project_workspace(project_id)
        return get_git_status(workspace)

    except FileNotFoundError:
        return {"error": "Project workspace not found."}

    except ValueError as exc:
        return {"error": str(exc)}

    except Exception:
        return {"error": "Unable to retrieve Git status."}

@mcp.tool()
def apply_change_with_approval(
    project_id: int,
    file_path: str,
    proposed_content: str,
    expected_hash: str,
    approval_token: str,
) -> dict:
    """Apply an approved change inside the selected project workspace."""

    if not MCP_APPROVAL_TOKEN:
        return {
            "success": False,
            "message": "Approval token is not configured.",
        }

    if not hmac.compare_digest(approval_token, MCP_APPROVAL_TOKEN):
        return {
            "success": False,
            "message": "Invalid approval token.",
        }

    try:
        workspace = get_project_workspace(project_id)

        return apply_approved_file_change(
            workspace,
            file_path,
            proposed_content,
            expected_hash,
        )

    except FileNotFoundError:
        return {
            "success": False,
            "message": "Project workspace or requested file not found.",
        }

    except ValueError as exc:
        return {
            "success": False,
            "message": str(exc),
        }

    except Exception:
        return {
            "success": False,
            "message": "Unable to apply the approved change.",
        }
    
@mcp.tool()
def read_file_for_proposal(project_id: int, file_path: str) -> str:
    """Read raw file content for a proposal in the selected project."""

    try:
        workspace = get_project_workspace(project_id)
        return read_file(workspace, file_path)

    except FileNotFoundError:
        return "Error: Project workspace or requested file not found."

    except PermissionError:
        return "Error: You do not have permission to access this file."

    except ValueError as exc:
        return f"Error: {exc}"

    except Exception:
        return "Error: Unable to read the requested file."

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8000,
    )