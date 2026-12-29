
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit


# Root directory of the MCP Engineering Workspace.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Local folder where repositories will be cloned.
WORKSPACES_ROOT = PROJECT_ROOT / "workspaces"

# Corresponding path visible inside the MCP Docker container.
MCP_WORKSPACES_ROOT = "/workspace/workspaces"


def validate_github_url(repository_url: str) -> str:
    """Accept only public HTTPS GitHub repository URLs."""

    if not isinstance(repository_url, str):
        raise ValueError("Repository URL must be a string.")

    parsed = urlsplit(repository_url.strip())

    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.username
        or parsed.password
        or parsed.port is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Only public HTTPS GitHub repository URLs are supported.")

    parts = parsed.path.strip("/").split("/")

    if len(parts) != 2:
        raise ValueError("Invalid GitHub repository URL.")

    owner, repository = parts

    if repository.endswith(".git"):
        repository = repository[:-4]

    valid_name = re.compile(r"^[A-Za-z0-9_.-]+$")

    if (
        not valid_name.fullmatch(owner)
        or not valid_name.fullmatch(repository)
        or owner in {".", ".."}
        or repository in {".", ".."}
    ):
        raise ValueError("Invalid GitHub owner or repository name.")

    return f"https://github.com/{owner}/{repository}.git"


def clone_github_repository(
    repository_url: str,
    project_id: int,
) -> str:
    """Clone a public GitHub repository into its isolated workspace."""

    validated_url = validate_github_url(repository_url)

    WORKSPACES_ROOT.mkdir(parents=True, exist_ok=True)

    workspace_name = f"project_{project_id}"
    target = (WORKSPACES_ROOT / workspace_name).resolve()

    if not target.is_relative_to(WORKSPACES_ROOT.resolve()):
        raise ValueError("Invalid workspace path.")

    if target.exists():
        raise FileExistsError("Workspace already exists.")

    try:
        subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                validated_url,
                str(target),
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=300,
        )

    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(target, ignore_errors=True)
        raise RuntimeError("Repository cloning timed out.") from exc

    except subprocess.CalledProcessError as exc:
        shutil.rmtree(target, ignore_errors=True)
        raise RuntimeError(
            "Could not clone the GitHub repository. "
            "Check that the repository is public and the URL is correct."
        ) from exc

    return f"{MCP_WORKSPACES_ROOT}/{workspace_name}"
