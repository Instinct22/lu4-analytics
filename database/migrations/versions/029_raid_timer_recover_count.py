"""raid_boss_timers.recover_count — how many times «Вернуть в очередь» ran this cycle

Revision ID: 029
Revises: 028
Create Date: 2026-12-02
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "029"
down_revision: Union[str, None] = "028"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "raid_boss_timers",
        sa.Column("recover_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.execute(
        """
        UPDATE raid_boss_timers AS t
        SET recover_count = COALESCE((
            SELECT COUNT(*)::integer
            FROM raid_timer_logs AS l
            WHERE l.boss_external_id = t.boss_external_id
              AND l.action = 'recover'
              AND l.logged_at > COALESCE((
                  SELECT MAX(s.logged_at)
                  FROM raid_timer_logs AS s
                  WHERE s.boss_external_id = t.boss_external_id
                    AND s.action = 'set'
              ), TIMESTAMPTZ '1970-01-01+00')
        ), 0)
        """
    )


def downgrade() -> None:
    op.drop_column("raid_boss_timers", "recover_count")
