"""Add working hours and booking capacity structures.

Revision ID: 0002_booking_system
Revises: 0001_initial_schema
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_booking_system"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("service", sa.Column("capacity_per_slot", sa.Integer(), nullable=True))

    op.add_column("booking", sa.Column("start_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("booking", sa.Column("end_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("booking", sa.Column("check_in_date", sa.Date(), nullable=True))
    op.add_column("booking", sa.Column("check_out_date", sa.Date(), nullable=True))
    op.alter_column("booking", "scheduled_at", existing_type=sa.DateTime(), nullable=True)

    op.create_table(
        "working_hour",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("open_time", sa.Time(), nullable=False),
        sa.Column("close_time", sa.Time(), nullable=False),
        sa.Column("business_id", sa.Integer(), nullable=False),
        sa.CheckConstraint("weekday >= 0 AND weekday <= 6", name="ck_working_hour_weekday_range"),
        sa.CheckConstraint("open_time < close_time", name="ck_working_hour_valid_range"),
        sa.ForeignKeyConstraint(["business_id"], ["business.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("business_id", "weekday", name="uq_working_hour_business_weekday"),
    )
    op.create_index("ix_working_hour_business_id", "working_hour", ["business_id"])

    op.create_table(
        "service_daily_capacity",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("capacity_date", sa.Date(), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.CheckConstraint("capacity > 0", name="ck_service_daily_capacity_positive"),
        sa.ForeignKeyConstraint(["service_id"], ["service.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("service_id", "capacity_date", name="uq_service_daily_capacity_date"),
    )
    op.create_index("ix_service_daily_capacity_service_id", "service_daily_capacity", ["service_id"])


def downgrade() -> None:
    op.drop_index("ix_service_daily_capacity_service_id", table_name="service_daily_capacity")
    op.drop_table("service_daily_capacity")
    op.drop_index("ix_working_hour_business_id", table_name="working_hour")
    op.drop_table("working_hour")
    op.execute("UPDATE booking SET scheduled_at = COALESCE(start_at, check_in_date::timestamp, CURRENT_TIMESTAMP) WHERE scheduled_at IS NULL")
    op.alter_column("booking", "scheduled_at", existing_type=sa.DateTime(), nullable=False)
    op.drop_column("booking", "check_out_date")
    op.drop_column("booking", "check_in_date")
    op.drop_column("booking", "end_at")
    op.drop_column("booking", "start_at")
    op.drop_column("service", "capacity_per_slot")
