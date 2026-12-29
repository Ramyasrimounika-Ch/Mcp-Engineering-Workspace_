from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.github_service import clone_github_repository
from app.database import get_db
from app.models import Project
from app.schemas import ProjectCreate, ProjectResponse
import io
import os
import zipfile
from pathlib import Path
from fastapi.responses import StreamingResponse

router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
)

@router.post(
    "/",
    response_model=ProjectResponse,
)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
):
    new_project = Project(
        name=project.name,
        description=project.description,
        repository_url=project.repository_url,
        owner_id=2,
    )

    db.add(new_project)

    try:
        # Generate the project ID before creating its workspace.
        db.flush()

        # Clone the repository only when a URL is provided.
        if project.repository_url:
            new_project.workspace_path = clone_github_repository(
                project.repository_url,
                new_project.id,
            )

        db.commit()
        db.refresh(new_project)

        return new_project

    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    except FileExistsError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    except Exception:
        db.rollback()
        raise

@router.get(
    "/",
    response_model=list[ProjectResponse],
)
def get_projects(
    db: Session = Depends(get_db),
):
    return db.query(Project).all()


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id)
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    return project

@router.get("/{project_id}/download")
def download_project(
    project_id: int,
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id)
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    if not project.workspace_path:
        raise HTTPException(
            status_code=400,
            detail="Project workspace is not available",
        )

    workspace = (
        Path(__file__).resolve().parents[3]
        / "workspaces"
        / f"project_{project_id}"
    ).resolve()

    workspaces_root = (
        Path(__file__).resolve().parents[3] / "workspaces"
    ).resolve()

    if not workspace.is_relative_to(workspaces_root):
        raise HTTPException(
            status_code=400,
            detail="Invalid project workspace",
        )

    if not workspace.exists() or not workspace.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Project workspace not found",
        )

    excluded_directories = {
        ".git",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
    }

    excluded_files = {
        ".env",
        ".env.local",
        ".env.production",
    }

    zip_buffer = io.BytesIO()

    try:
        with zipfile.ZipFile(
            zip_buffer,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
        ) as archive:

            for root, dirs, files in os.walk(workspace):
                dirs[:] = [
                    directory
                    for directory in dirs
                    if directory not in excluded_directories
                ]

                for filename in files:
                    if filename in excluded_files:
                        continue

                    file_path = Path(root) / filename

                    if file_path.is_symlink():
                        continue

                    relative_path = file_path.relative_to(workspace)

                    archive.write(
                        file_path,
                        arcname=relative_path.as_posix(),
                    )

    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail="Could not create project archive",
        ) from exc

    zip_buffer.seek(0)

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={
            "Content-Disposition": (
                f'attachment; filename="project_{project_id}.zip"'
            )
        },
    )

@router.delete(
    "/{project_id}",
)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
):
    project = (
        db.query(Project)
        .filter(Project.id == project_id)
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    db.delete(project)
    db.commit()

    return {
        "message": "Project deleted successfully"
    }