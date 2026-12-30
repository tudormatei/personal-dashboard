import math
from datetime import date, datetime, timedelta
from typing import Optional

from ..repositories.mastery import (
    add_history_entry,
    delete_activity,
    delete_history_entry,
    fetch_activities,
    fetch_activity,
    fetch_activity_history,
    insert_activity,
    update_activity,
    update_history_entry,
)
from ..schemas.mastery import (
    ActivityCreateRequest,
    ActivityResponse,
    ActivityStats,
    ActivityUpdateRequest,
    HistoryEntry,
    LoggedDayUpdateRequest,
    LogHoursRequest,
    Milestone,
    NextMilestone,
)
from ..constants.mastery import (
    DEFAULT_MAX_HOURS,
    FINAL_RANK_LABEL,
    HOURS_PER_RANK,
    MAX_HOURS_PER_DAY,
    MAX_RANKS,
    MIN_RANKS,
    PROGRESSION_CURVE,
    RANK_LABELS,
)


def pretty_round(value: float) -> float:
    return round(value, 2)


def _format_short(hours: float) -> str:
    if hours >= 1000:
        return f"{hours/1000:g}k"
    return f"{int(hours)}h"


def build_milestones(max_hours: float) -> list[Milestone]:
    rank_count = int(max_hours / HOURS_PER_RANK)
    rank_count = max(MIN_RANKS, min(MAX_RANKS, rank_count))

    milestones = []

    for i in range(1, rank_count):
        progress = (i / rank_count) ** PROGRESSION_CURVE
        hours = max(1, round(progress * max_hours))

        previous_hours = milestones[-1].hours if milestones else 0
        if hours <= previous_hours or hours >= max_hours:
            continue

        label = RANK_LABELS[len(milestones)]

        milestones.append(
            Milestone(
                label=label,
                hours=hours,
                short_label=_format_short(hours),
            )
        )

    milestones.append(
        Milestone(
            label=FINAL_RANK_LABEL,
            hours=max_hours,
            short_label=_format_short(max_hours),
        )
    )

    return sorted(milestones, key=lambda m: m.hours)


def calc_streak(history: list[HistoryEntry]) -> int:
    if not history:
        return 0

    by_date = {entry.date: entry.hours for entry in history}
    streak = 0
    cursor = date.today()

    if by_date.get(cursor, 0) == 0:
        cursor -= timedelta(days=1)

    while cursor in by_date and by_date[cursor] > 0:
        streak += 1
        cursor -= timedelta(days=1)

    return streak


def calc_window_hours(history: list[HistoryEntry], days: int) -> float:
    cutoff = date.today() - timedelta(days=days - 1)
    return pretty_round(sum(entry.hours for entry in history if entry.date >= cutoff))


def calc_today_hours(history: list[HistoryEntry]) -> float:
    today = date.today()
    for entry in history:
        if entry.date == today:
            return pretty_round(entry.hours)
    return 0.0


def get_current_level(total_hours: float, milestones: list[Milestone]) -> str:
    reached = [m for m in milestones if total_hours >= m.hours]
    return reached[-1].label if reached else "Not started"


def get_completed_milestones(
    total_hours: float, milestones: list[Milestone]
) -> list[Milestone]:
    return [m for m in milestones if total_hours >= m.hours]


def get_next_milestone(
    total_hours: float,
    milestones: list[Milestone],
) -> Optional[NextMilestone]:
    next_index = next(
        (i for i, m in enumerate(milestones) if total_hours < m.hours), None
    )
    if next_index is None:
        return None

    next_milestone = milestones[next_index]
    previous_milestone_hours = milestones[next_index - 1].hours if next_index > 0 else 0

    band_total = next_milestone.hours - previous_milestone_hours
    band_progress = total_hours - previous_milestone_hours

    progress_pct = min(100, max(0, round((band_progress / band_total) * 100)))
    distance_hours = pretty_round(max(0, next_milestone.hours - total_hours))

    return NextMilestone(
        label=next_milestone.label,
        hours=next_milestone.hours,
        short_label=next_milestone.short_label,
        distance_hours=distance_hours,
        progress_pct=progress_pct,
    )


def calc_progress_pct(total_hours: float, max_hours: float) -> float:
    permille = math.floor(round(total_hours / max_hours * 1000, 6))
    return min(100, permille / 10)


def build_activity_response(activity_row: dict) -> ActivityResponse:
    milestones = build_milestones(activity_row["max_hours"])
    history_rows = fetch_activity_history(activity_row["id"])

    history = [
        HistoryEntry(
            date=datetime.strptime(row["date"], "%Y-%m-%d").date(),
            hours=pretty_round(row["hours"]),
        )
        for row in history_rows
    ]

    total_hours = pretty_round(activity_row["total_hours"])
    current_level = get_current_level(total_hours, milestones)
    next_milestone = get_next_milestone(total_hours, milestones)
    completed_milestones = get_completed_milestones(total_hours, milestones)

    stats = ActivityStats(
        today_hours=calc_today_hours(history),
        weekly_hours=calc_window_hours(history, 7),
        monthly_hours=calc_window_hours(history, 30),
        streak_days=calc_streak(history),
        remaining_hours=pretty_round(max(activity_row["max_hours"] - total_hours, 0)),
        progress_pct=calc_progress_pct(total_hours, activity_row["max_hours"]),
    )

    return ActivityResponse(
        id=activity_row["id"],
        name=activity_row["name"],
        max_hours=pretty_round(activity_row["max_hours"]),
        total_hours=total_hours,
        milestones=milestones,
        history=history,
        current_level=current_level,
        next_milestone=next_milestone,
        stats=stats,
        completed_milestones=completed_milestones,
    )


def create_activity(payload: ActivityCreateRequest) -> ActivityResponse:
    activity_id = insert_activity(
        name=payload.name,
        max_hours=payload.max_hours or DEFAULT_MAX_HOURS,
        total_hours=payload.starting_hours,
    )

    activity = fetch_activity(activity_id)
    return build_activity_response(activity)


def get_activities() -> list[ActivityResponse]:
    return [build_activity_response(activity) for activity in fetch_activities()]


def get_activity(activity_id: int) -> Optional[ActivityResponse]:
    activity = fetch_activity(activity_id)
    if not activity:
        return None
    return build_activity_response(activity)


def edit_activity(
    activity_id: int, payload: ActivityUpdateRequest
) -> Optional[ActivityResponse]:
    if not fetch_activity(activity_id):
        return None

    update_activity(activity_id, name=payload.name, max_hours=payload.max_hours)
    return get_activity(activity_id)


def log_hours(activity_id: int, payload: LogHoursRequest) -> Optional[ActivityResponse]:
    if not fetch_activity(activity_id):
        return None

    entry_date = payload.entry_date or date.today()
    if entry_date > date.today():
        raise ValueError("The date cannot be in the future")

    logged_hours = sum(
        row["hours"]
        for row in fetch_activity_history(activity_id)
        if row["date"] == entry_date.isoformat()
    )
    if logged_hours + payload.hours > MAX_HOURS_PER_DAY:
        raise ValueError(
            f"A day has {MAX_HOURS_PER_DAY} hours, "
            f"{pretty_round(logged_hours):g} already logged"
        )

    add_history_entry(
        activity_id=activity_id,
        entry_date=entry_date.isoformat(),
        hours=payload.hours,
    )
    return get_activity(activity_id)


def edit_logged_day(
    activity_id: int, entry_date: date, payload: LoggedDayUpdateRequest
) -> Optional[ActivityResponse]:
    logged_dates = {row["date"] for row in fetch_activity_history(activity_id)}
    if entry_date.isoformat() not in logged_dates:
        return None

    if payload.entry_date > date.today():
        raise ValueError("The date cannot be in the future")

    if (
        payload.entry_date != entry_date
        and payload.entry_date.isoformat() in logged_dates
    ):
        raise ValueError("That day already has logged hours")

    update_history_entry(
        activity_id=activity_id,
        entry_date=entry_date.isoformat(),
        new_date=payload.entry_date.isoformat(),
        hours=payload.hours,
    )
    return get_activity(activity_id)


def remove_logged_day(activity_id: int, entry_date: date) -> Optional[ActivityResponse]:
    if not delete_history_entry(activity_id, entry_date.isoformat()):
        return None

    return get_activity(activity_id)


def remove_activity(activity_id: int) -> bool:
    activity = fetch_activity(activity_id)
    if not activity:
        return False

    return delete_activity(activity_id)
