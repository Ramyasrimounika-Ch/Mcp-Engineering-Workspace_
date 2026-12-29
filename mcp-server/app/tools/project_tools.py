from pathlib import Path
import subprocess
import hashlib
import os
import tempfile
PROJECT_ROOT = Path("/workspace") if Path("/workspace").exists() else Path(__file__).resolve().parents[3]

IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
    "build",
}


def list_files(directory: Path) -> list[str]:
    """Recursively list relevant project files."""

    files = []

    for path in directory.rglob("*"):
        if not path.is_file():
            continue

        if any(
            ignored in path.parts
            for ignored in IGNORED_DIRECTORIES
        ):
            continue

        files.append(str(path.relative_to(directory)))

    return sorted(files)

def read_file(directory: Path, file_path: str) -> str:
    """Safely read a permitted file inside the project directory."""

    if not isinstance(file_path, str) or not file_path.strip():
        raise ValueError("File path must not be empty")

    # Normalize separators so Windows-style traversal is also checked.
    normalized_path = file_path.replace("\\", "/")
    path_parts = normalized_path.split("/")

    if "\x00" in file_path:
        raise ValueError("Invalid file path")

    if Path(file_path).is_absolute() or (
        len(normalized_path) >= 3
        and normalized_path[1] == ":"
        and normalized_path[2] == "/"
    ):
        raise ValueError("Absolute paths are not allowed")

    if ".." in path_parts:
        raise ValueError("Path traversal is not allowed")

    # Block sensitive directories and credential files.
    sensitive_directories = {
        ".git",
        ".ssh",
        ".aws",
        ".azure",
    }

    if any(part.lower() in sensitive_directories for part in path_parts):
        raise ValueError("Access to sensitive directories is not allowed")

    filename = path_parts[-1].lower()

    if (
        filename == ".env"
        or (filename.startswith(".env.") and filename not in {
            ".env.example",
            ".env.sample",
        })
        or filename in {
            "id_rsa",
            "id_ed25519",
        }
        or filename.endswith((".pem", ".key", ".p12", ".pfx"))
    ):
        raise ValueError("Access to sensitive files is not allowed")

    root = directory.resolve()
    target = (root / normalized_path).resolve()

    if not target.is_relative_to(root):
        raise ValueError("Access outside the project is not allowed")

    if not target.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")

    return target.read_text(encoding="utf-8")

def analyze_project(directory: Path) -> dict:
    """Analyze the structure and file types of the project."""

    files = []

    for path in directory.rglob("*"):
        if not path.is_file():
            continue

        if any(
            ignored in path.parts
            for ignored in IGNORED_DIRECTORIES
        ):
            continue

        files.append(path)

    extension_counts: dict[str, int] = {}

    for file in files:
        extension = file.suffix.lower() or "[no extension]"
        extension_counts[extension] = (
            extension_counts.get(extension, 0) + 1
        )

    directories = set()

    for file in files:
        relative_path = file.relative_to(directory)

        for parent in relative_path.parents:
            if str(parent) != ".":
                directories.add(str(parent))

    return {
        "total_files": len(files),
        "total_directories": len(directories),
        "file_types": dict(sorted(extension_counts.items())),
    }

def get_git_status(directory: Path) -> dict:
    """Return the current Git branch and working tree status."""

    branch_result = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
    )

    status_result = subprocess.run(
        ["git", "status", "--short"],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
    )

    if branch_result.returncode != 0:
        raise RuntimeError("The project is not a Git repository")

    return {
        "branch": branch_result.stdout.strip(),
        "status": status_result.stdout.splitlines(),
    }


def apply_approved_file_change(
    directory: Path,
    file_path: str,
    proposed_content: str,
    expected_hash: str,
) -> dict:
    """Apply a previously approved change if the original file is unchanged."""

    # Reuse the existing path and sensitive-file validation.
    read_file(directory, file_path)

    target = (directory / file_path).resolve()

    original_content = target.read_text(encoding="utf-8")
    current_hash = hashlib.sha256(
        original_content.encode("utf-8")
    ).hexdigest()

    if current_hash != expected_hash:
        return {
            "success": False,
            "message": "File changed since proposal creation. Approval cannot be applied.",
        }

    if not isinstance(proposed_content, str):
        raise ValueError("Proposed content must be text.")

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target.parent,
            delete=False,
        ) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(proposed_content)
            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_path, target)

        return {
            "success": True,
            "message": "Approved file change applied successfully.",
        }

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()
