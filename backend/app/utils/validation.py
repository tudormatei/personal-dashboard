from datetime import datetime
from typing import List, Optional
from fastapi import HTTPException, status

MIN_YEAR = 1900
MAX_MA_WINDOW_DAYS = 3650


def validate_iso_date(
    date_str: Optional[str], field_name: str = "date"
) -> Optional[str]:
    if date_str is None:
        return None

    try:
        parsed = datetime.strptime(date_str, "%Y-%m-%d")
        if parsed.strftime("%Y-%m-%d") != date_str or parsed.year < MIN_YEAR:
            raise ValueError
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid ISO date for '{field_name}': {date_str}. Expected format YYYY-MM-DD.",
        )
    return date_str


def validate_ma_windows(ma_windows: str, field_name: str = "ma_windows") -> List[int]:
    try:
        windows = [int(x) for x in ma_windows.split(",")]
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{field_name}' must be a comma-separated list of integers.",
        )

    if any(not 0 < w <= MAX_MA_WINDOW_DAYS for w in windows):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"All values in '{field_name}' must be between 1 and {MAX_MA_WINDOW_DAYS}.",
        )

    return windows
