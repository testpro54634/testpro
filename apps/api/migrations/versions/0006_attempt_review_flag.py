"""Persist CBT mark-for-review state."""
from alembic import op
import sqlalchemy as sa

revision = "0006_attempt_review_flag"
down_revision = "0005_question_revisions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("attempt_answers", sa.Column(
        "is_marked_for_review", sa.Boolean(), nullable=False, server_default=sa.false()
    ))


def downgrade() -> None:
    op.drop_column("attempt_answers", "is_marked_for_review")
