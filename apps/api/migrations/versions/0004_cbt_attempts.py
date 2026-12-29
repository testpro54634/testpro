"""Add server-authoritative CBT attempts and persisted answers."""
from alembic import op
import sqlalchemy as sa

revision = "0004_cbt_attempts"
down_revision = "0003_exam_question_test_catalogue"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "test_attempts",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("test_id", sa.Uuid(as_uuid=False), sa.ForeignKey("tests.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="in_progress"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True)),
        sa.Column("score", sa.Integer()),
        sa.Column("correct_count", sa.Integer()),
        sa.Column("incorrect_count", sa.Integer()),
        sa.Column("unanswered_count", sa.Integer()),
        sa.CheckConstraint("status IN ('in_progress', 'submitted', 'expired')", name="ck_test_attempts_status"),
    )
    op.create_index("ix_test_attempts_user_test", "test_attempts", ["user_id", "test_id"])
    op.create_table(
        "attempt_answers",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("attempt_id", sa.Uuid(as_uuid=False), sa.ForeignKey("test_attempts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("test_question_id", sa.Uuid(as_uuid=False), sa.ForeignKey("test_questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("selected_option_ids", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("attempt_id", "test_question_id", name="uq_attempt_answer_item"),
    )


def downgrade() -> None:
    op.drop_table("attempt_answers")
    op.drop_index("ix_test_attempts_user_test", table_name="test_attempts")
    op.drop_table("test_attempts")
