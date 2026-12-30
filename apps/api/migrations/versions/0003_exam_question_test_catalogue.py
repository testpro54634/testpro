"""Exam catalogue, versioned question bank, and test definitions."""
from alembic import op
import sqlalchemy as sa

revision = "0003_exam_question_test_catalogue"
down_revision = "0002_one_time_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PostgreSQL's default Alembic version_num is VARCHAR(32), but later
    # revision identifiers exceed that length. Widen before Alembic records
    # this revision at the end of the migration.
    if op.get_bind().dialect.name == "postgresql":
        op.alter_column(
            "alembic_version",
            "version_num",
            existing_type=sa.String(length=32),
            type_=sa.String(length=128),
            existing_nullable=False,
        )
    op.create_table(
        "exams",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_exams_slug", "exams", ["slug"], unique=True)

    op.create_table(
        "tests",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("exam_id", sa.Uuid(as_uuid=False), sa.ForeignKey("exams.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("total_marks", sa.Integer(), nullable=False),
        sa.Column("negative_marking", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_paid", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("price_paise", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("attempt_limit", sa.Integer()),
        sa.Column("available_from", sa.DateTime(timezone=True)),
        sa.Column("available_until", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('draft', 'scheduled', 'published', 'archived')", name="ck_tests_status"),
        sa.CheckConstraint("duration_minutes > 0", name="ck_tests_duration_positive"),
        sa.CheckConstraint("total_marks >= 0", name="ck_tests_marks_nonnegative"),
        sa.CheckConstraint("negative_marking >= 0", name="ck_tests_negative_nonnegative"),
        sa.CheckConstraint("price_paise >= 0", name="ck_tests_price_nonnegative"),
    )
    op.create_index("ix_tests_exam_status", "tests", ["exam_id", "status"])

    op.create_table(
        "questions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("exam_id", sa.Uuid(as_uuid=False), sa.ForeignKey("exams.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("question_type", sa.String(24), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("prompt", sa.JSON(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("correct_option_ids", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.JSON()),
        sa.Column("subject", sa.String(100), nullable=False),
        sa.Column("topic", sa.String(120), nullable=False),
        sa.Column("difficulty", sa.String(12), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("question_type IN ('single_choice', 'multiple_choice')", name="ck_questions_type"),
        sa.CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name="ck_questions_difficulty"),
    )
    op.create_index("ix_questions_exam_subject_topic", "questions", ["exam_id", "subject", "topic"])

    op.create_table(
        "test_questions",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("test_id", sa.Uuid(as_uuid=False), sa.ForeignKey("tests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Uuid(as_uuid=False), sa.ForeignKey("questions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("question_version", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("marks", sa.Integer(), nullable=False),
        sa.Column("negative_marks", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("position > 0", name="ck_test_questions_position_positive"),
        sa.CheckConstraint("marks >= 0", name="ck_test_questions_marks_nonnegative"),
        sa.CheckConstraint("negative_marks >= 0", name="ck_test_questions_negative_nonnegative"),
    )
    op.create_index("ix_test_questions_test_position", "test_questions", ["test_id", "position"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_test_questions_test_position", table_name="test_questions")
    op.drop_table("test_questions")
    op.drop_index("ix_questions_exam_subject_topic", table_name="questions")
    op.drop_table("questions")
    op.drop_index("ix_tests_exam_status", table_name="tests")
    op.drop_table("tests")
    op.drop_index("ix_exams_slug", table_name="exams")
    op.drop_table("exams")
    # This is the earliest revision with an identifier over 32 chars.
    # All subsequent revisions have been downgraded before this point.
    if op.get_bind().dialect.name == "postgresql":
        op.alter_column(
            "alembic_version",
            "version_num",
            existing_type=sa.String(length=128),
            type_=sa.String(length=32),
            existing_nullable=False,
        )
