"""Add basic meeting intelligence fields."""
from alembic import op
import sqlalchemy as sa

revision = "0002_meeting_intelligence"
down_revision = "0001_meeting_ingestion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("meetings", sa.Column("summary", sa.Text(), nullable=True))
    op.add_column("meetings", sa.Column("discussion_topics", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("meetings", sa.Column("key_decisions", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("meetings", sa.Column("analysis_status", sa.String(length=20), nullable=False, server_default="pending"))
    op.add_column("meetings", sa.Column("analysis_error", sa.Text(), nullable=True))
    op.create_check_constraint("ck_meetings_analysis_status", "meetings", "analysis_status IN ('pending', 'processing', 'completed', 'failed')")
    op.create_index("ix_meetings_analysis_status", "meetings", ["analysis_status"])


def downgrade() -> None:
    op.drop_index("ix_meetings_analysis_status", table_name="meetings")
    op.drop_constraint("ck_meetings_analysis_status", "meetings", type_="check")
    op.drop_column("meetings", "analysis_error")
    op.drop_column("meetings", "analysis_status")
    op.drop_column("meetings", "key_decisions")
    op.drop_column("meetings", "discussion_topics")
    op.drop_column("meetings", "summary")
