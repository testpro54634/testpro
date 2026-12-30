"""Add result release policy and one-active-attempt constraint."""
from alembic import op
import sqlalchemy as sa

revision = "0008_result_release_and_attempt_guard"
down_revision = "0007_decimal_scoring"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tests", sa.Column("result_release_mode", sa.String(length=16), nullable=False, server_default="immediate"))
    op.add_column("tests", sa.Column("result_release_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tests", sa.Column("results_published", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("tests", sa.Column("answer_key_visible", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("tests", sa.Column("explanations_visible", sa.Boolean(), nullable=False, server_default=sa.true()))
    with op.batch_alter_table("tests") as batch:
        batch.create_check_constraint("ck_tests_result_release_mode", "result_release_mode IN ('immediate', 'scheduled', 'manual')")
    op.create_index("uq_test_attempts_one_active", "test_attempts", ["user_id", "test_id"],
                    unique=True, postgresql_where=sa.text("status = 'in_progress'"),
                    sqlite_where=sa.text("status = 'in_progress'"))


def downgrade() -> None:
    op.drop_index("uq_test_attempts_one_active", table_name="test_attempts")
    with op.batch_alter_table("tests") as batch:
        batch.drop_constraint("ck_tests_result_release_mode", type_="check")
    op.drop_column("tests", "explanations_visible")
    op.drop_column("tests", "answer_key_visible")
    op.drop_column("tests", "results_published")
    op.drop_column("tests", "result_release_at")
    op.drop_column("tests", "result_release_mode")
