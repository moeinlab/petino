"""Add timezone to business profiles."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_business_timezone"
down_revision: Union[str, None] = "0002_booking_system"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "business",
        sa.Column("timezone", sa.String(), nullable=False, server_default="Asia/Tehran"),
    )


def downgrade() -> None:
    op.drop_column("business", "timezone")
