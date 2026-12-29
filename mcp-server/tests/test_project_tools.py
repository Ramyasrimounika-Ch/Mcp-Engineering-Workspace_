
from pathlib import Path

import pytest

from app.tools.project_tools import (
    analyze_project, get_git_status,
    list_files,
    read_file,
)


def test_read_valid_file(tmp_path: Path):
    (tmp_path / "example.txt").write_text(
        "Hello, workspace!",
        encoding="utf-8",
    )

    result = read_file(tmp_path, "example.txt")

    assert result == "Hello, workspace!"


def test_reject_path_traversal(tmp_path: Path):
    with pytest.raises(ValueError):
        read_file(tmp_path, "../outside.txt")


def test_reject_env_file(tmp_path: Path):
    (tmp_path / ".env").write_text(
        "SECRET=value",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        read_file(tmp_path, ".env")


def test_missing_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        read_file(tmp_path, "missing.txt")


def test_list_project_files(tmp_path: Path):
    (tmp_path / "main.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )
    (tmp_path / "notes.txt").write_text(
        "test notes",
        encoding="utf-8",
    )

    result = list_files(tmp_path)

    assert "main.py" in result
    assert "notes.txt" in result


def test_analyze_project_structure(tmp_path: Path):
    (tmp_path / "main.py").write_text(
        "print('hello')",
        encoding="utf-8",
    )
    (tmp_path / "notes.txt").write_text(
        "test notes",
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "helper.py").write_text(
        "# helper",
        encoding="utf-8",
    )

    result = analyze_project(tmp_path)

    assert result["total_files"] == 3
    assert result["total_directories"] == 1
    assert result["file_types"][".py"] == 2
    assert result["file_types"][".txt"] == 1


def test_get_git_status(tmp_path: Path):
    import subprocess

    subprocess.run(
        ["git", "init"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    result = get_git_status(tmp_path)

    assert isinstance(result, dict)
    assert "branch" in result
    assert "status" in result
    assert isinstance(result["status"], list)
