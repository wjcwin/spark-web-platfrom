"""Initial database migration - Create all tables.

Revision ID: 001_initial
Revises:
Create Date: 2026-04-09

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # SparkTask table
    op.create_table(
        "spark_tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("image", sa.String(500), nullable=False),
        sa.Column("main_class", sa.String(500), nullable=True),
        sa.Column("main_application_file", sa.String(1000), nullable=True),
        sa.Column("arguments", postgresql.JSONB, server_default="[]"),
        sa.Column("spark_config", postgresql.JSONB, server_default="{}"),
        sa.Column("driver_config", postgresql.JSONB, server_default="{}"),
        sa.Column("executor_config", postgresql.JSONB, server_default="{}"),
        sa.Column("retry_count", sa.Integer, server_default="0"),
        sa.Column("retry_interval", sa.Integer, server_default="60"),
        sa.Column("alert_channels", postgresql.JSONB, server_default="[]"),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # Workflow table
    op.create_table(
        "workflows",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("tasks", postgresql.JSONB, nullable=False),
        sa.Column("failure_policy", sa.String(50), server_default="stop"),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # ExecutionRecord table
    op.create_table(
        "execution_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("workflow_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("workflow_step_index", sa.Integer, nullable=True),
        sa.Column("spark_app_id", sa.String(255), nullable=True),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("trigger_source", sa.String(50), nullable=False),
        sa.Column("start_time", sa.TIMESTAMP, nullable=True),
        sa.Column("end_time", sa.TIMESTAMP, nullable=True),
        sa.Column("duration", sa.Integer, nullable=True),
        sa.Column("logs", sa.Text, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("retry_count", sa.Integer, server_default="0"),
        sa.Column("webui_url", sa.String(500), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_execution_task_id", "execution_records", ["task_id"])
    op.create_index("idx_execution_workflow_id", "execution_records", ["workflow_id"])
    op.create_index("idx_execution_status", "execution_records", ["status"])
    op.create_index("idx_execution_created_at", "execution_records", ["created_at"], postgresql_using="btree")

    # CodeRepository table
    op.create_table(
        "code_repositories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("username", sa.String(255), nullable=False),
        sa.Column("password", sa.String(255), nullable=False),
        sa.Column("branches", postgresql.JSONB, server_default="[]"),
        sa.Column("last_sync_at", sa.TIMESTAMP, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # BuildRecord table
    op.create_table(
        "build_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("repo_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("branch", sa.String(255), nullable=False),
        sa.Column("commit_hash", sa.String(40), nullable=True),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("image_tag", sa.String(500), nullable=True),
        sa.Column("build_log", sa.Text, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.TIMESTAMP, nullable=True),
    )
    op.create_foreign_key("fk_build_repo", "build_records", "code_repositories", ["repo_id"], ["id"])

    # AlertChannel table
    op.create_table(
        "alert_channels",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("config", postgresql.JSONB, nullable=False),
        sa.Column("verified", sa.Boolean, server_default="false"),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )

    # SchedulePlan table
    op.create_table(
        "schedule_plans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target_type", sa.String(50), nullable=False),
        sa.Column("cron_expression", sa.String(100), nullable=False),
        sa.Column("next_run_time", sa.TIMESTAMP, nullable=True),
        sa.Column("status", sa.String(50), server_default="active"),
        sa.Column("last_run_time", sa.TIMESTAMP, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_schedule_next_run", "schedule_plans", ["next_run_time"], postgresql_where="status = 'active'")

    # AIAnalysisReport table
    op.create_table(
        "ai_analysis_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("execution_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("task_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("workflow_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("analysis_type", sa.String(50), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("tokens_used", sa.Integer, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP, nullable=False, server_default=sa.func.now()),
    )
    op.create_index("idx_analysis_execution", "ai_analysis_reports", ["execution_id"])
    op.create_index("idx_analysis_task", "ai_analysis_reports", ["task_id"])


def downgrade() -> None:
    op.drop_table("ai_analysis_reports")
    op.drop_table("schedule_plans")
    op.drop_table("alert_channels")
    op.drop_table("build_records")
    op.drop_table("code_repositories")
    op.drop_table("execution_records")
    op.drop_table("workflows")
    op.drop_table("spark_tasks")