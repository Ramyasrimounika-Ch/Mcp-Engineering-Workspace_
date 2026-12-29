"""add project id to code change proposals

Revision ID: f74744cc6419
Revises: 644858125071
Create Date: 2026-11-11 18:43:06.655769

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f74744cc6419'
down_revision: Union[str, Sequence[str], None] = '644858125071'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "code_change_proposals",
        sa.Column("project_id", sa.Integer(), nullable=True),
    )

    op.create_foreign_key(
        "fk_code_change_proposals_project_id",
        "code_change_proposals",
        "projects",
        ["project_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_code_change_proposals_project_id",
        "code_change_proposals",
        type_="foreignkey",
    )

    op.drop_column("code_change_proposals", "project_id")