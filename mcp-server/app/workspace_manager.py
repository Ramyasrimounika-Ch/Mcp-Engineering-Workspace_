
from pathlib import Path


WORKSPACES_ROOT = Path("/workspace/workspaces").resolve()


def get_project_workspace(project_id: int) -> Path:
    """Return the isolated workspace for a valid project ID."""

    if not isinstance(project_id, int) or isinstance(project_id, bool):
        raise ValueError("Invalid project ID.")

    if project_id <= 0:
        raise ValueError("Invalid project ID.")

    workspace = (WORKSPACES_ROOT / f"project_{project_id}").resolve()

    if not workspace.is_relative_to(WORKSPACES_ROOT):
        raise ValueError("Invalid workspace path.")

    if not workspace.exists() or not workspace.is_dir():
        raise FileNotFoundError("Project workspace not found.")

    return workspace
