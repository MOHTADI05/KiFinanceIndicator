"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-04
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(320), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "subscriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("stripe_customer_id", sa.String(128)),
        sa.Column("stripe_subscription_id", sa.String(128)),
        sa.Column("plan", sa.String(64), server_default="free"),
        sa.Column("status", sa.String(64), server_default="inactive"),
        sa.Column("current_period_end", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_subscriptions_user_id", "subscriptions", ["user_id"])
    op.create_table(
        "analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("symbol", sa.String(64)),
        sa.Column("asset_class", sa.String(32)),
        sa.Column("timeframe", sa.String(16)),
        sa.Column("status", sa.String(32), server_default="queued"),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_analyses_user_id", "analyses", ["user_id"])
    op.create_index("ix_analyses_created_at", "analyses", ["created_at"])
    op.create_table(
        "analysis_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("analyses.id"), unique=True),
        sa.Column("report_json", postgresql.JSONB()),
        sa.Column("forecast_json", postgresql.JSONB()),
        sa.Column("data_source", sa.String(64)),
        sa.Column("data_fetched_at", sa.DateTime(timezone=True)),
        sa.Column("candle_count", sa.Integer()),
        sa.Column("kronos_model", sa.String(64)),
        sa.Column("forecast_horizon", sa.Integer()),
        sa.Column("lookback", sa.Integer()),
    )
    op.create_table(
        "uploaded_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("analysis_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("analyses.id"), unique=True),
        sa.Column("storage_path", sa.String(512), nullable=False),
        sa.Column("file_type", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "usage_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("tokens_used", sa.Integer()),
        sa.Column("cost_estimate", sa.Float()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_usage_records_user_id", "usage_records", ["user_id"])
    op.create_table(
        "forecast_ledger",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("symbol", sa.String(64), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("horizon_candles", sa.Integer(), nullable=False),
        sa.Column("forecast_paths_summary", postgresql.JSONB()),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("realized_outcome", postgresql.JSONB()),
        sa.Column("score", postgresql.JSONB()),
    )
    op.create_index("ix_forecast_ledger_symbol", "forecast_ledger", ["symbol"])
    op.create_table(
        "market_data_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("provider", sa.String(64), nullable=False),
        sa.Column("asset_class", sa.String(32), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true()),
        sa.Column("metadata_json", postgresql.JSONB()),
        sa.UniqueConstraint("provider", "asset_class", name="uq_provider_asset"),
    )


def downgrade() -> None:
    op.drop_table("market_data_sources")
    op.drop_table("forecast_ledger")
    op.drop_table("usage_records")
    op.drop_table("uploaded_images")
    op.drop_table("analysis_results")
    op.drop_table("analyses")
    op.drop_table("subscriptions")
    op.drop_table("users")
