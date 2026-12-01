"""Prevent duplicate studies for the same subject and side.

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("studies") as batch_op:
        batch_op.create_unique_constraint(
            op.f("uq_studies_subject_code_laterality"),
            ["subject_code", "laterality"],
        )


def downgrade() -> None:
    with op.batch_alter_table("studies") as batch_op:
        batch_op.drop_constraint(
            op.f("uq_studies_subject_code_laterality"), type_="unique"
        )
