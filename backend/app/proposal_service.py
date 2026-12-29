import hashlib

from sqlalchemy.orm import Session

from app.models import CodeChangeProposal


def create_proposal(
    db: Session,
    project_id: int,
    file_path: str,
    original_content: str,
    proposed_content: str,
) -> CodeChangeProposal:
    original_hash = hashlib.sha256(
        original_content.encode("utf-8")
    ).hexdigest()

    proposal = CodeChangeProposal(
        project_id=project_id,
        file_path=file_path,
        original_content=original_content,
        proposed_content=proposed_content,
        original_hash=original_hash,
        status="pending",
    )

    db.add(proposal)
    db.commit()
    db.refresh(proposal)

    return proposal