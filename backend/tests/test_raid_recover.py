"""Overdue raid timers reopen on a doubled window without changing catalog respawn."""

from datetime import datetime, timedelta, timezone

from services.raid_timers import (
    evaluate_timer_phase,
    next_overdue_recover,
    recover_overdue_killed_at,
    timer_is_wide,
)


def test_hekaton_prime_overdue_one_hour():
    # 12h ± 2h. Latest spawn was 16:00, now is 17:00 (overdue 1h).
    min_sec = 10 * 3600
    max_sec = 14 * 3600
    killed = datetime(2026, 12, 1, 2, 0, tzinfo=timezone.utc)
    now = datetime(2026, 12, 1, 17, 0, tzinfo=timezone.utc)

    new_killed = recover_overdue_killed_at(
        killed, min_sec, max_sec, wide_window=False, now=now
    )

    # 17:00 − 2h − 2h − 1h + 10h = 22:00, and the window lasts 8h until 06:00.
    assert new_killed == datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
    assert evaluate_timer_phase(
        new_killed, min_sec, max_sec, now, wide_window=True
    ) == "waiting"
    assert evaluate_timer_phase(
        new_killed,
        min_sec,
        max_sec,
        datetime(2026, 12, 1, 22, 0, tzinfo=timezone.utc),
        wide_window=True,
    ) == "window"
    assert evaluate_timer_phase(
        new_killed,
        min_sec,
        max_sec,
        datetime(2026, 12, 2, 5, 0, tzinfo=timezone.utc),
        wide_window=True,
    ) == "window"
    assert evaluate_timer_phase(
        new_killed,
        min_sec,
        max_sec,
        datetime(2026, 12, 2, 6, 0, tzinfo=timezone.utc),
        wide_window=True,
    ) == "overdue"
    # Catalog window without the flag is still 4 hours, not 8.
    assert evaluate_timer_phase(
        new_killed,
        min_sec,
        max_sec,
        datetime(2026, 12, 2, 2, 30, tzinfo=timezone.utc),
        wide_window=False,
    ) == "overdue"


def test_eight_plus_minus_two_overdue_one_hour_opens_in_one_hour():
    min_sec = 6 * 3600
    max_sec = 10 * 3600
    killed = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
    now = datetime(2026, 12, 1, 11, 0, tzinfo=timezone.utc)

    new_killed = recover_overdue_killed_at(
        killed, min_sec, max_sec, wide_window=False, now=now
    )

    assert new_killed is not None
    start = new_killed + timedelta(seconds=min_sec)
    assert start == now + timedelta(hours=1)
    assert evaluate_timer_phase(
        new_killed, min_sec, max_sec, start + timedelta(hours=7, minutes=59), wide_window=True
    ) == "window"


def test_pressing_later_does_not_shift_the_window():
    min_sec = 10 * 3600
    max_sec = 14 * 3600
    killed = datetime(2026, 12, 1, 2, 0, tzinfo=timezone.utc)
    at_17 = recover_overdue_killed_at(
        killed,
        min_sec,
        max_sec,
        now=datetime(2026, 12, 1, 17, 0, tzinfo=timezone.utc),
    )
    at_19 = recover_overdue_killed_at(
        killed,
        min_sec,
        max_sec,
        now=datetime(2026, 12, 1, 19, 0, tzinfo=timezone.utc),
    )
    assert at_17 == at_19


def test_string_false_is_not_a_wide_window():
    assert timer_is_wide(False) is False
    assert timer_is_wide("false") is False
    assert timer_is_wide("f") is False
    assert timer_is_wide(True) is True


def test_fresh_kill_is_ordinary_cycle_even_if_wide_flag_sticks():
    """Start during an open window must count from the new kill, catalog window only."""
    min_sec = 10 * 3600
    max_sec = 14 * 3600
    now = datetime(2026, 12, 1, 20, 0, tzinfo=timezone.utc)
    # 12h ± 2h, 30 minutes into the catalog window: 3:30 left.
    killed_old = now - timedelta(hours=10, minutes=30)
    assert evaluate_timer_phase(killed_old, min_sec, max_sec, now, wide_window=False) == "window"

    fresh = now
    assert evaluate_timer_phase(fresh, min_sec, max_sec, now, wide_window=False) == "waiting"
    # A stuck wide flag must not pull a brand-new kill into the overdue list.
    # The doubled window only applies to the recovered anchor, which is not this kill.
    assert evaluate_timer_phase(fresh, min_sec, max_sec, now, wide_window=True) == "waiting"


def test_future_kill_starts_a_normal_wait():
    """A kill a few minutes ahead uses the catalog window and is not overdue."""
    min_sec = 10 * 3600
    max_sec = 14 * 3600
    now = datetime(2026, 12, 1, 17, 0, tzinfo=timezone.utc)
    killed = now + timedelta(minutes=5)
    assert evaluate_timer_phase(killed, min_sec, max_sec, now, wide_window=False) == "waiting"
    assert (
        evaluate_timer_phase(
            killed, min_sec, max_sec, now + timedelta(minutes=5), wide_window=False
        )
        == "waiting"
    )


def test_second_return_from_overdue_is_unknown():
    assert next_overdue_recover(0, False) == "recover"
    assert next_overdue_recover(0, True) == "recover"
    assert next_overdue_recover(1, True) == "unknown"
    assert next_overdue_recover(1, False) == "unknown"
    assert next_overdue_recover(2, True) == "ignore"


def test_recover_skips_timer_that_is_not_overdue():
    now = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
    killed = now - timedelta(hours=2)
    assert (
        recover_overdue_killed_at(killed, 6 * 3600, 10 * 3600, now=now) is None
    )
