from datetime import date
from typing import List

from fastapi import APIRouter, HTTPException, Response, status

from ...schemas.mastery import (
    ActivityCreateRequest,
    ActivityResponse,
    ActivityUpdateRequest,
    LoggedDayUpdateRequest,
    LogHoursRequest,
)
from ...services.mastery import (
    create_activity,
    edit_activity,
    edit_logged_day,
    get_activity,
    get_activities,
    log_hours,
    remove_activity,
    remove_logged_day,
)

router = APIRouter(prefix="/mastery", tags=["mastery"])


@router.post("/", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED)
def create_mastery_activity(payload: ActivityCreateRequest) -> ActivityResponse:
    return create_activity(payload)


@router.get("/", response_model=List[ActivityResponse])
def list_mastery_activities() -> List[ActivityResponse]:
    return get_activities()


@router.get("/{activity_id}", response_model=ActivityResponse)
def get_mastery_activity(activity_id: int) -> ActivityResponse:
    activity = get_activity(activity_id)
    if activity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found",
        )
    return activity


@router.put("/{activity_id}", response_model=ActivityResponse)
def update_mastery_activity(
    activity_id: int,
    payload: ActivityUpdateRequest,
) -> ActivityResponse:
    activity = edit_activity(activity_id, payload)
    if activity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found",
        )
    return activity


@router.post("/{activity_id}/log", response_model=ActivityResponse)
def log_activity_hours(
    activity_id: int,
    payload: LogHoursRequest,
) -> ActivityResponse:
    try:
        activity = log_hours(activity_id=activity_id, payload=payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if activity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found",
        )

    return activity


@router.put("/{activity_id}/history/{entry_date}", response_model=ActivityResponse)
def update_logged_day(
    activity_id: int,
    entry_date: date,
    payload: LoggedDayUpdateRequest,
) -> ActivityResponse:
    try:
        activity = edit_logged_day(activity_id, entry_date, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if activity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Logged day not found",
        )
    return activity


@router.delete("/{activity_id}/history/{entry_date}", response_model=ActivityResponse)
def delete_logged_day(activity_id: int, entry_date: date) -> ActivityResponse:
    activity = remove_logged_day(activity_id, entry_date)
    if activity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Logged day not found",
        )
    return activity


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mastery_activity(activity_id: int) -> Response:
    deleted = remove_activity(activity_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
