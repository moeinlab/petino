"""Add service-specific unavailable calendar dates."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_service_unavailable_dates"
down_revision: Union[str, None] = "0003_business_timezone"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "service_unavailable_date",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("service_id", sa.Integer(), nullable=False),
        sa.Column("unavailable_date", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["service_id"], ["service.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("service_id", "unavailable_date", name="uq_service_unavailable_date"),
    )
    op.create_index(
        op.f("ix_service_unavailable_date_service_id"),
        "service_unavailable_date",
        ["service_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_service_unavailable_date_service_id"), table_name="service_unavailable_date")
    op.drop_table("service_unavailable_date")
