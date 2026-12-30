"""Use fixed-point decimal values for exam marks and scores."""
from alembic import op
import sqlalchemy as sa

revision = "0007_decimal_scoring"
down_revision = "0006_attempt_review_flag"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("tests") as batch:
        batch.alter_column("total_marks", existing_type=sa.Integer(), type_=sa.Numeric(10, 2), existing_nullable=False)
        batch.alter_column("negative_marking", existing_type=sa.Integer(), type_=sa.Numeric(10, 2), existing_nullable=False)
    with op.batch_alter_table("test_questions") as batch:
        batch.alter_column("marks", existing_type=sa.Integer(), type_=sa.Numeric(10, 2), existing_nullable=False)
        batch.alter_column("negative_marks", existing_type=sa.Integer(), type_=sa.Numeric(10, 2), existing_nullable=False)
    with op.batch_alter_table("test_attempts") as batch:
        batch.alter_column("score", existing_type=sa.Integer(), type_=sa.Numeric(12, 2), existing_nullable=True)


def downgrade() -> None:
    with op.batch_alter_table("test_attempts") as batch:
        batch.alter_column("score", existing_type=sa.Numeric(12, 2), type_=sa.Integer(), existing_nullable=True)
    with op.batch_alter_table("test_questions") as batch:
        batch.alter_column("negative_marks", existing_type=sa.Numeric(10, 2), type_=sa.Integer(), existing_nullable=False)
        batch.alter_column("marks", existing_type=sa.Numeric(10, 2), type_=sa.Integer(), existing_nullable=False)
    with op.batch_alter_table("tests") as batch:
        batch.alter_column("negative_marking", existing_type=sa.Numeric(10, 2), type_=sa.Integer(), existing_nullable=False)
        batch.alter_column("total_marks", existing_type=sa.Numeric(10, 2), type_=sa.Integer(), existing_nullable=False)
