from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status as http_status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, WFHRequest, LeaveRequest
from app.schemas import WFHCreate, WFHResponse
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/wfh",
    tags=["Work From Home"]
)


ACTIVE_STATUSES = ["PENDING", "APPROVED"]


# --------------------------------------------------
# CREATE WFH REQUEST
# --------------------------------------------------

@router.post(
    "",
    response_model=WFHResponse,
    status_code=http_status.HTTP_201_CREATED
)
def create_wfh(
    wfh_data: WFHCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Check overlapping active WFH requests
    existing_wfh = db.query(WFHRequest).filter(
        WFHRequest.user_id == current_user.id,
        WFHRequest.status.in_(ACTIVE_STATUSES),
        WFHRequest.start_date <= wfh_data.end_date,
        WFHRequest.end_date >= wfh_data.start_date
    ).first()

    if existing_wfh:
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="An active WFH request already overlaps these dates"
        )

    # Check overlapping FULL_DAY leave requests
    existing_leave = db.query(LeaveRequest).filter(
        LeaveRequest.user_id == current_user.id,
        LeaveRequest.status.in_(ACTIVE_STATUSES),
        LeaveRequest.duration_type == "FULL_DAY",
        LeaveRequest.date >= wfh_data.start_date,
        LeaveRequest.date <= wfh_data.end_date
    ).first()

    if existing_leave:
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="WFH cannot overlap with an active full-day leave"
        )

    # Create new WFH request
    new_wfh = WFHRequest(
        user_id=current_user.id,
        start_date=wfh_data.start_date,
        end_date=wfh_data.end_date,
        reason=wfh_data.reason,
        status="PENDING"
    )

    db.add(new_wfh)
    db.commit()
    db.refresh(new_wfh)

    return new_wfh


# --------------------------------------------------
# GET MY WFH REQUESTS
# --------------------------------------------------

@router.get(
    "/me",
    response_model=list[WFHResponse]
)
def get_my_wfh_requests(
    status: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Validate date range
    if from_date and to_date and from_date > to_date:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="from_date cannot be later than to_date"
        )

    query = db.query(WFHRequest).filter(
        WFHRequest.user_id == current_user.id
    )

    if status:
        query = query.filter(
            WFHRequest.status == status.upper()
        )

    # Include requests overlapping the requested date range
    if from_date:
        query = query.filter(
            WFHRequest.end_date >= from_date
        )

    if to_date:
        query = query.filter(
            WFHRequest.start_date <= to_date
        )

    return query.order_by(
        WFHRequest.created_at.desc()
    ).all()


# --------------------------------------------------
# CANCEL WFH REQUEST
# --------------------------------------------------

@router.post("/{wfh_id}/cancel")
def cancel_wfh(
    wfh_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    wfh = db.query(WFHRequest).filter(
        WFHRequest.id == wfh_id,
        WFHRequest.user_id == current_user.id
    ).first()

    # Check ownership
    if wfh is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="WFH request not found"
        )

    # Only pending requests can be cancelled
    if wfh.status != "PENDING":
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="Only pending WFH requests can be cancelled"
        )

    wfh.status = "CANCELLED"

    db.commit()

    return {
        "message": "WFH request cancelled successfully",
        "wfh_id": wfh.id,
        "status": wfh.status
    }