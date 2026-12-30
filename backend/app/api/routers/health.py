from fastapi import APIRouter, HTTPException, UploadFile, File, status
from typing import Dict, List, Literal, Optional

from ...utils.validation import validate_iso_date, validate_ma_windows
from ...schemas.coverage import ImportCoverage
from ...schemas.health import (
    GoalUpdateRequest,
    HealthGoals,
    MaintenanceEstimate,
    Nutrient,
    NutrientStats,
    UploadResponse,
    WeightResponse,
    WorkoutStats,
)
from ...services.health import (
    InvalidHealthExportError,
    estimate_maintenance,
    get_goals,
    get_health_coverage,
    get_macros_stats,
    get_weight_stats,
    get_workout_stats,
    process_health_file,
    remove_goal,
    set_goal,
)

router = APIRouter(prefix="/health")


@router.post("/", status_code=status.HTTP_201_CREATED)
def upload_health(file: UploadFile = File(...)) -> UploadResponse:
    if not file.size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )

    try:
        return process_health_file(file.file)
    except InvalidHealthExportError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/coverage")
def health_coverage() -> List[ImportCoverage]:
    return get_health_coverage()


@router.get("/goals")
def health_goals() -> HealthGoals:
    return get_goals()


@router.put("/goals/{metric}")
def update_health_goal(
    metric: Literal["weight"] | Nutrient, payload: GoalUpdateRequest
) -> HealthGoals:
    try:
        return set_goal(metric, payload.value)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.delete("/goals/{metric}")
def delete_health_goal(metric: Literal["weight"] | Nutrient) -> HealthGoals:
    return remove_goal(metric)


@router.get("/weight")
def weight_history(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    ma_windows: Optional[str] = "7,30,90",
) -> List[WeightResponse] | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")
    validate_ma_windows(ma_windows)

    return get_weight_stats(
        start_date=start_date,
        end_date=end_date,
        ma_windows=ma_windows,
    )


@router.get("/maintenance")
def maintenance_calories(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> MaintenanceEstimate | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return estimate_maintenance(
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/macros")
def macros_history(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    ma_windows: Optional[str] = "7,30,90",
) -> Dict[str, NutrientStats] | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")
    validate_ma_windows(ma_windows)

    return get_macros_stats(
        start_date=start_date,
        end_date=end_date,
        ma_windows=ma_windows,
    )


@router.get("/workouts")
def workout_history(
    start_date: Optional[str] = None, end_date: Optional[str] = None
) -> WorkoutStats | None:
    validate_iso_date(start_date, "start_date")
    validate_iso_date(end_date, "end_date")

    return get_workout_stats(
        start_date=start_date,
        end_date=end_date,
    )
