"""track embedding model

Revision ID: e2a731d5f421
Revises: 9f48c2c2d019
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e2a731d5f421"
down_revision: str | Sequence[str] | None = "9f48c2c2d019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "source_documents",
        sa.Column("embedding_model", sa.String(100), server_default="legacy-unknown", nullable=False),
    )
    op.add_column(
        "source_documents",
        sa.Column("embedding_dimensions", sa.Integer(), server_default="0", nullable=False),
    )
    op.alter_column("source_documents", "embedding_model", server_default=None)
    op.alter_column("source_documents", "embedding_dimensions", server_default=None)


def downgrade() -> None:
    op.drop_column("source_documents", "embedding_dimensions")
    op.drop_column("source_documents", "embedding_model")
