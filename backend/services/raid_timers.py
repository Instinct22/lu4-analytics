"""Raid boss timer phase evaluation (mirrors frontend/src/lib/raidTimers.ts)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.raid import RaidBoss, RaidBossTimer
from services.admin_settings import get_raid_hidden

TimerPhase = Literal["idle", "waiting", "soon", "window", "overdue"]
LifeStatus = Literal["yes", "no"]

SOON_SEC = 30 * 60


def next_overdue_recover(recover_count: int, _wide_window: bool) -> Literal["recover", "unknown", "ignore"]:
    """Only the second overdue «Вернуть в очередь» drops the boss out of a known window.

    The doubled-window flag is the first return. The counter records each button press.
    """
    count = max(0, int(recover_count or 0))
    if count >= 2:
        return "ignore"
    if count == 1:
        return "unknown"
    return "recover"


def respawn_is_unknown(recover_count: int) -> bool:
    return max(0, int(recover_count or 0)) >= 2


def timer_is_wide(value: object) -> bool:
    """True only for a real boolean flag. A text 'false' must not count as wide."""
    if isinstance(value, str):
        return value.strip().lower() in {"1", "t", "true", "yes"}
    return value is True or value == 1


def window_bounds(
    killed_at: datetime,
    min_sec: int,
    max_sec: int,
    *,
    wide_window: bool = False,
) -> tuple[float, float]:
    """Earliest and latest spawn timestamps for one kill.

    wide_window keeps the catalog minimum and doubles the window width.
    """
    if killed_at.tzinfo is None:
        killed_at = killed_at.replace(tzinfo=timezone.utc)
    width = max_sec - min_sec
    min_at = killed_at.timestamp() + min_sec
    # Ordinary cycles keep the catalog end (base + variance). Doubling is only
    # for a timer explicitly returned from the overdue list.
    max_at = min_at + width * 2 if wide_window else killed_at.timestamp() + max_sec
    return min_at, max_at


def recover_overdue_killed_at(
    killed_at: datetime,
    min_sec: int,
    max_sec: int,
    *,
    wide_window: bool = False,
    now: datetime | None = None,
) -> datetime | None:
    """New kill anchor for an overdue boss, or None if the timer is not overdue.

    Window start = now − full window − overdue + minimum respawn.
    That is the same instant as the previous window start plus the minimum respawn.
    The caller stores wide_window so this cycle lasts twice the catalog window.
    The boss catalog respawn (base ± variance) is not modified.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    _, max_at = window_bounds(killed_at, min_sec, max_sec, wide_window=wide_window)
    now_ts = now.timestamp()
    if now_ts < max_at:
        return None
    width = max_sec - min_sec
    return datetime.fromtimestamp(max_at - width, tz=timezone.utc)


def evaluate_timer_phase(
    killed_at: datetime,
    min_sec: int,
    max_sec: int,
    now: datetime | None = None,
    *,
    wide_window: bool = False,
) -> TimerPhase:
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    min_at, max_at = window_bounds(
        killed_at, min_sec, max_sec, wide_window=wide_window
    )
    now_ts = now.timestamp()
    remaining_to_min = min_at - now_ts

    if now_ts >= max_at:
        return "overdue"
    if now_ts >= min_at:
        return "window"
    if remaining_to_min <= SOON_SEC:
        return "soon"
    return "waiting"


def life_from_phase(phase: TimerPhase) -> LifeStatus:
    if phase in ("soon", "window", "overdue"):
        return "yes"
    return "no"


def build_boss_life_list(db: Session, *, now: datetime | None = None) -> list[dict[str, str]]:
    if now is None:
        now = datetime.now(timezone.utc)

    hidden_ids = set(get_raid_hidden(db).get("hiddenIds") or [])
    bosses = db.scalars(select(RaidBoss).order_by(RaidBoss.level, RaidBoss.name)).all()
    timers = {
        t.boss_external_id: t
        for t in db.scalars(select(RaidBossTimer)).all()
    }

    result: list[dict[str, str]] = []
    for boss in bosses:
        if boss.external_id in hidden_ids:
            continue

        phase: TimerPhase = "idle"
        timer = timers.get(boss.external_id)
        if (
            timer is not None
            and not respawn_is_unknown(getattr(timer, "recover_count", 0) or 0)
            and boss.respawn_min_sec is not None
            and boss.respawn_max_sec is not None
        ):
            phase = evaluate_timer_phase(
                timer.killed_at,
                boss.respawn_min_sec,
                boss.respawn_max_sec,
                now,
                wide_window=timer_is_wide(getattr(timer, "wide_window", False)),
            )

        result.append({"name": boss.name, "life": life_from_phase(phase)})

    return result
