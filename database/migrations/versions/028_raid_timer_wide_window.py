"""raid_boss_timers.wide_window — doubled respawn window for one recovered cycle

Revision ID: 028
Revises: 027
Create Date: 2026-12-01
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "028"
down_revision: Union[str, None] = "027"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "raid_boss_timers",
        sa.Column("wide_window", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("raid_boss_timers", "wide_window")
