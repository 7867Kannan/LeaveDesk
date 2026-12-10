from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status as http_status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, LeaveRequest, WFHRequest
from app.schemas import LeaveCreate, LeaveResponse
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/leaves",
    tags=["Leave Management"]
)


ACTIVE_STATUSES = ["PENDING", "APPROVED"]


# --------------------------------------------------
# CALCULATE LEAVE DAYS
# --------------------------------------------------

def calculate_days(data: LeaveCreate) -> float:

    if data.duration_type == "FULL_DAY":
        return 1.0

    if data.duration_type == "HALF_DAY":
        return 0.5

    if data.duration_type == "HOURS":
        return data.hours / 8

    return 0.0


# --------------------------------------------------
# CHECK LEAVE OVERLAPPING
# --------------------------------------------------

def check_leave_overlap(
    db: Session,
    user_id: int,
    leave_data: LeaveCreate
):

    # Check whether an active WFH request overlaps this date.
    # Only FULL_DAY leave conflicts with WFH.

    if leave_data.duration_type == "FULL_DAY":

        existing_wfh = db.query(WFHRequest).filter(
            WFHRequest.user_id == user_id,
            WFHRequest.status.in_(ACTIVE_STATUSES),
            WFHRequest.start_date <= leave_data.date,
            WFHRequest.end_date >= leave_data.date
        ).first()

        if existing_wfh:
            raise HTTPException(
                status_code=http_status.HTTP_409_CONFLICT,
                detail="Full-day leave cannot overlap with an active WFH request"
            )

    # Check existing active leave requests.

    existing_requests = db.query(LeaveRequest).filter(
        LeaveRequest.user_id == user_id,
        LeaveRequest.date == leave_data.date,
        LeaveRequest.status.in_(ACTIVE_STATUSES)
    ).all()

    for existing in existing_requests:

        # FULL_DAY conflicts with every other active request.
        if (
            existing.duration_type == "FULL_DAY"
            or leave_data.duration_type == "FULL_DAY"
        ):
            raise HTTPException(
                status_code=http_status.HTTP_409_CONFLICT,
                detail="A full-day leave conflicts with this date"
            )

        # Opposite HALF_DAY requests are allowed.
        if (
            existing.duration_type == "HALF_DAY"
            and leave_data.duration_type == "HALF_DAY"
            and existing.half != leave_data.half
        ):
            continue

        # Other combinations are treated as conflicts.
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="An active leave request already exists for this date"
        )


# --------------------------------------------------
# CREATE LEAVE REQUEST
# --------------------------------------------------

@router.post(
    "",
    response_model=LeaveResponse,
    status_code=http_status.HTTP_201_CREATED
)
def create_leave(
    leave_data: LeaveCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    check_leave_overlap(
        db,
        current_user.id,
        leave_data
    )

    new_leave = LeaveRequest(
        user_id=current_user.id,
        date=leave_data.date,
        leave_type=leave_data.leave_type,
        duration_type=leave_data.duration_type,
        half=leave_data.half,
        hours=leave_data.hours,
        reason=leave_data.reason,
        status="PENDING"
    )

    db.add(new_leave)
    db.commit()
    db.refresh(new_leave)

    return new_leave


# --------------------------------------------------
# GET MY LEAVE REQUESTS
# --------------------------------------------------

@router.get(
    "/me",
    response_model=list[LeaveResponse]
)
def get_my_leaves(
    status: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Validate date range.
    if from_date and to_date and from_date > to_date:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="from_date cannot be later than to_date"
        )

    query = db.query(LeaveRequest).filter(
        LeaveRequest.user_id == current_user.id
    )

    # Filter by request status.
    if status:
        query = query.filter(
            LeaveRequest.status == status.upper()
        )

    # Filter by starting date.
    if from_date:
        query = query.filter(
            LeaveRequest.date >= from_date
        )

    # Filter by ending date.
    if to_date:
        query = query.filter(
            LeaveRequest.date <= to_date
        )

    return query.order_by(
        LeaveRequest.created_at.desc()
    ).all()


# --------------------------------------------------
# CANCEL LEAVE REQUEST
# --------------------------------------------------

@router.post("/{leave_id}/cancel")
def cancel_leave(
    leave_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    leave = db.query(LeaveRequest).filter(
        LeaveRequest.id == leave_id,
        LeaveRequest.user_id == current_user.id
    ).first()

    # Request does not belong to this user.
    if leave is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Leave request not found"
        )

    # Only pending requests can be cancelled.
    if leave.status != "PENDING":
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="Only pending leave requests can be cancelled"
        )

    leave.status = "CANCELLED"

    db.commit()

    return {
        "message": "Leave request cancelled successfully",
        "leave_id": leave.id,
        "status": leave.status
    }