from collections import Counter
from math import ceil
import xml.etree.ElementTree as ET
import zipfile
import zlib
import numpy as np
import pandas as pd
from typing import BinaryIO, Dict, List, Optional, Tuple

from ..utils.formatting import serialize_dataframe_for_json
from ..constants.config import TIMEZONE
from ..constants.health import (
    AVERAGE_DAYS_PER_MONTH,
    BODY_MASS_TYPE,
    DURATION_UNITS_MIN,
    ENERGY_UNITS_KCAL,
    GOAL_LIMITS,
    INCOMPLETE_DAY_RATIO,
    KCALPERKG,
    MACRO_TYPES,
    MASS_UNITS_KG,
    MAX_GOAL_DAYS,
    MAX_LOGGING_GAP_DAYS,
    MIN_TREND_DAYS,
    NUTRIENT_UNITS,
    RELEVANT_RECORD_TYPES,
    RELEVANT_WORKOUT_TYPES,
)
from ..repositories.health import (
    delete_goal,
    fetch_goals,
    fetch_record_coverage,
    fetch_records,
    fetch_workout_coverage,
    fetch_workouts,
    replace_health_data,
    save_goal,
)
from ..models.health import HealthRecord, WorkoutSession
from ..schemas.coverage import ImportCoverage
from ..schemas.health import HealthGoals


class InvalidHealthExportError(ValueError):
    pass


def process_health_file(file: BinaryIO) -> dict:
    try:
        records, workouts = read_health_export(file)
    except ET.ParseError as e:
        raise InvalidHealthExportError(f"File is not valid XML: {e}")
    except (zipfile.BadZipFile, zlib.error):
        raise InvalidHealthExportError("The zip file is damaged")

    if not records and not workouts:
        raise InvalidHealthExportError(
            "No supported health records found, existing data was kept"
        )

    records = drop_repeated_meals(records)
    ensure_export_is_newer(records, workouts)
    replace_health_data(records, workouts)

    return {"imported": (len(records) + len(workouts))}


def drop_repeated_meals(records: List[HealthRecord]) -> List[HealthRecord]:
    seen = Counter()
    kept_count = Counter()
    kept = []

    for record in records:
        if record.type in MACRO_TYPES.values():
            meal = (record.type, record.date.date(), round(record.value, 1))
            seen[meal, record.source] += 1
            if seen[meal, record.source] <= kept_count[meal]:
                continue
            kept_count[meal] += 1

        kept.append(record)

    return kept


def ensure_export_is_newer(
    records: List[HealthRecord], workouts: List[WorkoutSession]
) -> None:
    stored = {c.source: c.last_date for c in get_health_coverage()}
    if not stored:
        return

    dates = {
        "Weight": [r.date for r in records if r.type == BODY_MASS_TYPE],
        "Macros": [r.date for r in records if r.type in MACRO_TYPES.values()],
        "Workouts": [w.start for w in workouts],
    }

    missing = [source for source in stored if not dates[source]]
    if missing:
        raise InvalidHealthExportError(
            f"The export has no {' or '.join(missing).lower()} data, "
            "existing data was kept"
        )

    export_end = max(max(d) for d in dates.values() if d).date()
    stored_end = max(stored.values())
    if export_end < stored_end:
        raise InvalidHealthExportError(
            f"The export ends on {export_end}, before your latest data "
            f"on {stored_end}, existing data was kept"
        )


def read_health_export(
    file: BinaryIO,
) -> Tuple[List[HealthRecord], List[WorkoutSession]]:
    is_zip = file.read(2) == b"PK"
    file.seek(0)

    if not is_zip:
        return parse_apple_health_xml(file)

    with zipfile.ZipFile(file) as archive:
        exports = [
            entry
            for entry in archive.infolist()
            if entry.filename.lower().endswith(".xml")
            and not entry.filename.lower().endswith("_cda.xml")
        ]
        if not exports:
            raise InvalidHealthExportError("The zip file has no Apple Health export")

        with archive.open(max(exports, key=lambda e: e.file_size)) as export:
            return parse_apple_health_xml(export)


def get_health_coverage() -> List[ImportCoverage]:
    by_type = {row[0]: row[1:] for row in fetch_record_coverage()}
    macros = [by_type[t] for t in MACRO_TYPES.values() if t in by_type]
    weight = by_type.get(BODY_MASS_TYPE)
    workouts = fetch_workout_coverage()

    coverage = {}
    if weight:
        coverage["Weight"] = weight
    if macros:
        coverage["Macros"] = (
            sum(m[0] for m in macros),
            min(m[1] for m in macros),
            max(m[2] for m in macros),
        )
    if workouts[0]:
        coverage["Workouts"] = workouts

    return [
        ImportCoverage(
            source=source, records=records, first_date=first_date, last_date=last_date
        )
        for source, (records, first_date, last_date) in coverage.items()
    ]


def parse_apple_health_xml(
    file: BinaryIO,
) -> Tuple[List[HealthRecord], List[WorkoutSession]]:
    records: List[HealthRecord] = []
    workouts: List[WorkoutSession] = []
    root = None
    depth = 0

    for event, element in ET.iterparse(file, events=("start", "end")):
        if event == "start":
            if root is None:
                root = element
            depth += 1
            continue

        depth -= 1
        if depth != 1:
            continue

        if element.tag == "Record":
            record = parse_record(element)
            if record:
                records.append(record)
        elif element.tag == "Workout":
            workout = parse_workout(element)
            if workout:
                workouts.append(workout)

        root.clear()

    return records, workouts


def parse_record(element: ET.Element) -> Optional[HealthRecord]:
    record_type = element.get("type")
    if record_type not in RELEVANT_RECORD_TYPES:
        return None

    try:
        value = float(element.get("value"))
    except (TypeError, ValueError):
        return None

    units = MASS_UNITS_KG if record_type == BODY_MASS_TYPE else NUTRIENT_UNITS
    if record_type == MACRO_TYPES["calories"]:
        units = ENERGY_UNITS_KCAL

    return HealthRecord(
        type=record_type,
        date=parse_local_datetime(element.get("startDate")),
        value=value * get_unit_factor(units, element.get("unit")),
        source=element.get("sourceName", ""),
    )


def get_unit_factor(units: Dict[str, float], unit: Optional[str]) -> float:
    if unit not in units:
        raise InvalidHealthExportError(f"Unsupported unit '{unit}' in the export")

    return units[unit]


def parse_workout(element: ET.Element) -> Optional[WorkoutSession]:
    workout_type = element.get("workoutActivityType")
    if workout_type not in RELEVANT_WORKOUT_TYPES:
        return None

    try:
        duration = float(element.get("duration"))
    except (TypeError, ValueError):
        return None

    return WorkoutSession(
        type=workout_type,
        start=parse_local_datetime(element.get("startDate")),
        end=parse_local_datetime(element.get("endDate")),
        duration_min=duration
        * get_unit_factor(DURATION_UNITS_MIN, element.get("durationUnit")),
    )


def parse_local_datetime(value: str) -> pd.Timestamp:
    parsed = pd.to_datetime(value)
    return parsed.tz_convert(TIMEZONE).tz_localize(None) if parsed.tzinfo else parsed


def get_lookback_start(
    start_date: Optional[str], ma_windows: Tuple[int, ...]
) -> Optional[str]:
    if not start_date:
        return None

    lookback_start = pd.Timestamp(start_date) - pd.Timedelta(days=2 * max(ma_windows))
    return lookback_start.strftime("%Y-%m-%d")


def trim_to_start(df: pd.DataFrame, start_date: Optional[str]) -> pd.DataFrame:
    if not start_date:
        return df

    return df[pd.to_datetime(df["date"]) >= pd.Timestamp(start_date)]


def add_moving_averages(df_daily: pd.DataFrame, ma_windows: Tuple[int, ...]):
    days = pd.DatetimeIndex(pd.to_datetime(df_daily["date"])).normalize()
    values = pd.Series(df_daily["value"].to_numpy(), index=days)

    for window in ma_windows:
        full_window_start = days[0] + pd.Timedelta(days=window - 1)
        averages = values.rolling(f"{window}D").mean()
        df_daily[f"ma{window}"] = averages.where(days >= full_window_start).to_numpy()


def get_goals() -> HealthGoals:
    return HealthGoals(**fetch_goals())


def set_goal(metric: str, value: float) -> HealthGoals:
    lowest, highest = GOAL_LIMITS[metric]
    if not lowest <= value <= highest:
        raise ValueError(f"Goal must be between {lowest} and {highest}")

    save_goal(metric, value)
    return get_goals()


def remove_goal(metric: str) -> HealthGoals:
    delete_goal(metric)
    return get_goals()


def get_weight_stats(
    start_date,
    end_date,
    ma_windows,
):
    ma_windows: Tuple[int, ...] = tuple(map(int, ma_windows.split(",")))

    records = fetch_records(
        record_type=BODY_MASS_TYPE,
        start_date=get_lookback_start(start_date, ma_windows),
        end_date=end_date,
    )

    df = pd.DataFrame(records)
    if df.empty:
        return None

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    if df.empty:
        return []

    grouped = df.groupby(df["date"].dt.date)
    df_daily = pd.DataFrame(
        {"date": grouped["date"].min().values, "value": grouped["value"].mean().values}
    ).sort_values("date")

    add_moving_averages(df_daily, ma_windows)

    df_daily = trim_to_start(df_daily, start_date)
    if df_daily.empty:
        return None

    return serialize_dataframe_for_json(df_daily, 1)


def get_daily_values(
    record_type: str, start_date: Optional[str], end_date: Optional[str], how: str
) -> pd.Series:
    records = pd.DataFrame(
        fetch_records(record_type=record_type, start_date=start_date, end_date=end_date),
        columns=["type", "date", "value"],
    )
    days = pd.to_datetime(records["date"]).dt.normalize()
    return records.groupby(days)["value"].agg(how).sort_index()


def get_daily_slope(daily: pd.Series) -> float:
    days = daily.index.map(pd.Timestamp.toordinal).to_numpy()
    return float(np.polyfit(days - days[0], daily.to_numpy(), 1)[0])


def estimate_maintenance(
    start_date,
    end_date,
):
    weight = get_daily_values(
        BODY_MASS_TYPE, start_date, end_date, "mean"
    )
    if len(weight) < 2:
        return None

    calories = get_daily_values(
        "HKQuantityTypeIdentifierDietaryEnergyConsumed", start_date, end_date, "sum"
    )

    return {
        "weight_metrics": compute_weight_metrics(weight, get_goals().weight),
        "calorie_metrics": compute_calorie_metrics(weight, calories),
    }


def compute_weight_metrics(weight: pd.Series, goal_weight: Optional[float]) -> dict:
    start_weight, current_weight = weight.iloc[[0, -1]].round(1)
    kg_per_day = get_daily_slope(weight)
    progress_pct, goal_date = None, None

    if goal_weight is not None:
        progress_pct, eta_days = compute_goal_progress(
            start_weight, current_weight, goal_weight, kg_per_day
        )
        if eta_days is not None and eta_days <= MAX_GOAL_DAYS:
            days = ceil(round(eta_days, 6))
            goal_date = (weight.index[-1] + pd.Timedelta(days=days)).date()

    return {
        "start_weight": start_weight,
        "current_weight": current_weight,
        "total_weight_change": round(current_weight - start_weight, 1),
        "kg_per_day": round(kg_per_day, 3),
        "kg_per_week": round(kg_per_day * 7, 3),
        "kg_per_month": round(kg_per_day * AVERAGE_DAYS_PER_MONTH, 3),
        "days_used": len(weight),
        "goal_weight": goal_weight,
        "progress_pct": progress_pct,
        "estimated_goal_date": goal_date,
    }


def compute_goal_progress(
    start_weight: float, current_weight: float, goal_weight: float, kg_per_day: float
) -> Tuple[float, Optional[float]]:
    needed = goal_weight - start_weight
    remaining = goal_weight - current_weight

    if remaining == 0 or needed * remaining < 0:
        return 100, 0

    progress_pct = max(0, (1 - remaining / needed) * 100) if needed else 0
    eta_days = remaining / kg_per_day if remaining * kg_per_day > 0 else None

    return round(progress_pct, 1), eta_days


def compute_calorie_metrics(weight: pd.Series, calories: pd.Series) -> Optional[dict]:
    complete = calories[calories >= calories.median() * INCOMPLETE_DAY_RATIO]
    if complete.empty:
        return None

    gaps = complete.index.to_series().diff() > pd.Timedelta(days=MAX_LOGGING_GAP_DAYS)
    eaten = burned = days = 0

    for _, period in complete.groupby(gaps.cumsum()):
        weighed = weight[period.index[0] : period.index[-1]]
        if len(weighed) < 2:
            continue
        if (weighed.index[-1] - weighed.index[0]).days < MIN_TREND_DAYS:
            continue

        stored_per_day = get_daily_slope(weighed) * KCALPERKG
        eaten += period.sum()
        burned += period.sum() - stored_per_day * len(period)
        days += len(period)

    if not days:
        return None

    return {
        "estimated_maintenance_calories": round(burned / days),
        "avg_daily_calories": round(eaten / days),
    }


def get_macros_stats(
    start_date,
    end_date,
    ma_windows,
):

    ma_windows: Tuple[int, ...] = tuple(map(int, ma_windows.split(",")))

    result = {}

    for nutrient_name, record_type in MACRO_TYPES.items():
        records = fetch_records(
            record_type=record_type,
            start_date=get_lookback_start(start_date, ma_windows),
            end_date=end_date,
        )
        stats = compute_nutrient_stats(
            records,
            ma_windows=ma_windows,
            start_date=start_date,
        )
        if not stats:
            continue

        result[nutrient_name] = stats

    if not len(result):
        return None

    return result


def compute_nutrient_stats(
    records,
    ma_windows,
    start_date,
):
    df = pd.DataFrame(records)
    if df.empty:
        return None

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["day"] = df["date"].dt.date

    grouped = df.groupby("day")
    df_daily = pd.DataFrame(
        {
            "date": grouped["day"].min().values,
            "value": grouped["value"].sum().values,
        }
    ).sort_values("date")

    add_moving_averages(df_daily, ma_windows)

    df_daily = trim_to_start(df_daily, start_date)
    if df_daily.empty:
        return None

    std_dev = df_daily["value"].std() if len(df_daily) > 1 else 0

    period_summary = {
        "total": round(df_daily["value"].sum(), 0),
        "average_per_day": round(df_daily["value"].mean(), 0),
        "min_per_day": round(df_daily["value"].min(), 0),
        "max_per_day": round(df_daily["value"].max(), 0),
        "std_dev": round(std_dev, 0),
    }

    return {
        "daily": serialize_dataframe_for_json(df_daily, 0),
        "summary": period_summary,
    }


def count_sessions(starts: pd.Series, frequency: str) -> Dict[pd.Period, int]:
    periods = starts.dt.to_period(frequency)
    full_range = pd.period_range(periods.min(), periods.max(), freq=frequency)
    return periods.value_counts().reindex(full_range, fill_value=0).to_dict()


def get_workout_stats(
    start_date,
    end_date,
):

    records = fetch_workouts(
        record_type="HKWorkoutActivityTypeTraditionalStrengthTraining",
        start_date=start_date,
        end_date=end_date,
    )

    df = pd.DataFrame(records)
    if df.empty:
        return None

    df["start"] = pd.to_datetime(df["start"], errors="coerce")
    df["end"] = pd.to_datetime(df["end"], errors="coerce")
    df["duration_min"] = pd.to_numeric(df["duration_min"], errors="coerce")
    df = df.dropna(subset=["start", "duration_min"])

    df_daily = df.groupby(df["start"].dt.date)["duration_min"].sum().reset_index()
    df_daily.rename(columns={"start": "date", "duration_min": "duration"}, inplace=True)
    df_daily["duration"] = df_daily["duration"].round(2)
    df_daily["date"] = pd.to_datetime(df_daily["date"]).dt.strftime("%Y-%m-%dT%H:%M:%S")

    total_sessions = int(df.shape[0])
    total_duration = float(df["duration_min"].sum().round(2))
    avg_session = float(df["duration_min"].mean().round(2))
    longest_session = float(df["duration_min"].max().round(2))

    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    df["weekday"] = pd.Categorical(
        df["start"].dt.day_name(), categories=weekday_order, ordered=True
    )
    sessions_per_weekday = df["weekday"].value_counts().reindex(weekday_order).to_dict()

    sessions_per_week = {
        "{0}-W{1}".format(*week.start_time.isocalendar()): count
        for week, count in count_sessions(df["start"], "W").items()
    }
    sessions_per_month = {
        str(month): count for month, count in count_sessions(df["start"], "M").items()
    }

    full_dates = pd.date_range(start=df_daily["date"].min(), end=df_daily["date"].max())
    workout_days = pd.Series(0, index=full_dates)
    workout_days[df_daily["date"]] = 1

    max_streak = 0
    current_streak = 0
    rest_days_allowed = 1
    rest_count = 0

    for val in workout_days:
        if val == 1:
            current_streak += 1 + rest_count
            rest_count = 0
        elif current_streak and rest_count < rest_days_allowed:
            rest_count += 1
        else:
            current_streak = 0
            rest_count = 0
        max_streak = max(max_streak, current_streak)

    return {
        "daily_stats": serialize_dataframe_for_json(df_daily, 0),
        "total_sessions": total_sessions,
        "total_duration_min": round(total_duration, 0),
        "avg_session_duration_min": round(avg_session, 0),
        "longest_session_min": round(longest_session, 0),
        "sessions_per_weekday": sessions_per_weekday,
        "sessions_per_week": sessions_per_week,
        "sessions_per_month": sessions_per_month,
        "longest_streak_days": max_streak,
    }
