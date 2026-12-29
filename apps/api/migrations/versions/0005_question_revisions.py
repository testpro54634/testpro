"""Persist immutable question revisions for historical test scoring."""
from alembic import op
import sqlalchemy as sa

revision = "0005_question_revisions"
down_revision = "0004_cbt_attempts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "question_revisions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("question_id", sa.Uuid(as_uuid=False), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("question_id", "version", name="uq_question_revision_version"),
    )


def downgrade() -> None:
    op.drop_table("question_revisions")
