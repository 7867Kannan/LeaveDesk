from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status as http_status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, LeaveRequest, WFHRequest
from app.dependencies import manager_required
from app.schemas import DecisionRequest, RejectionRequest


router = APIRouter(
    prefix="/manager",
    tags=["Manager Approval"]
)


# ==================================================
# MANAGER REQUEST QUEUE
# ==================================================

@router.get("/requests")
def get_manager_requests(
    status: str = "PENDING",
    employee_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    current_user: User = Depends(manager_required),
    db: Session = Depends(get_db)
):

    # Validate date range
    if from_date and to_date and from_date > to_date:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="from_date cannot be later than to_date"
        )

    # Find employees reporting to this manager
    employee_query = db.query(User.id).filter(
        User.manager_id == current_user.id
    )

    if employee_id is not None:

        employee = db.query(User).filter(
            User.id == employee_id,
            User.manager_id == current_user.id
        ).first()

        if employee is None:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="You can only view requests from your direct reports"
            )

        employee_query = employee_query.filter(
            User.id == employee_id
        )

    employee_ids = [row[0] for row in employee_query.all()]

    # Fetch leave requests
    leave_query = db.query(LeaveRequest).filter(
        LeaveRequest.user_id.in_(employee_ids),
        LeaveRequest.status == status.upper()
    )

    if from_date:
        leave_query = leave_query.filter(
            LeaveRequest.date >= from_date
        )

    if to_date:
        leave_query = leave_query.filter(
            LeaveRequest.date <= to_date
        )

    leaves = leave_query.all()

    # Fetch WFH requests
    wfh_query = db.query(WFHRequest).filter(
        WFHRequest.user_id.in_(employee_ids),
        WFHRequest.status == status.upper()
    )

    if from_date:
        wfh_query = wfh_query.filter(
            WFHRequest.end_date >= from_date
        )

    if to_date:
        wfh_query = wfh_query.filter(
            WFHRequest.start_date <= to_date
        )

    wfh_requests = wfh_query.all()

    # Combine leave and WFH requests
    results = []

    for leave in leaves:
        results.append({
            "request_type": "LEAVE",
            "id": leave.id,
            "employee_id": leave.user_id,
            "date": leave.date,
            "leave_type": leave.leave_type,
            "duration_type": leave.duration_type,
            "half": leave.half,
            "hours": leave.hours,
            "reason": leave.reason,
            "status": leave.status
        })

    for wfh in wfh_requests:
        results.append({
            "request_type": "WFH",
            "id": wfh.id,
            "employee_id": wfh.user_id,
            "start_date": wfh.start_date,
            "end_date": wfh.end_date,
            "reason": wfh.reason,
            "status": wfh.status
        })

    # Newest requests first
    results.sort(
        key=lambda item: (
            item.get("date") or item.get("start_date")
        ),
        reverse=True
    )

    return results


# ==================================================
# COMMON APPROVAL FUNCTION
# ==================================================

def decide_request(
    request,
    current_user: User,
    decision: str,
    comment: str | None
):

    # Only pending requests can be decided
    if request.status != "PENDING":
        raise HTTPException(
            status_code=http_status.HTTP_409_CONFLICT,
            detail="Only pending requests can be decided"
        )

    request.status = decision
    request.decided_by = current_user.id
    request.decided_at = datetime.now(timezone.utc)
    request.decision_comment = comment


# ==================================================
# LEAVE APPROVAL
# ==================================================

@router.post("/leaves/{leave_id}/approve")
def approve_leave(
    leave_id: int,
    decision_data: DecisionRequest | None = None,
    current_user: User = Depends(manager_required),
    db: Session = Depends(get_db)
):

    leave = db.query(LeaveRequest).filter(
        LeaveRequest.id == leave_id
    ).first()

    if leave is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Leave request not found"
        )

    # Verify direct-report ownership
    employee = db.query(User).filter(
        User.id == leave.user_id,
        User.manager_id == current_user.id
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You cannot decide this employee's request"
        )

    comment = (
        decision_data.comment
        if decision_data is not None
        else None
    )

    decide_request(
        leave,
        current_user,
        "APPROVED",
        comment
    )

    db.commit()
    db.refresh(leave)

    return {
        "message": "Leave approved successfully",
        "request_id": leave.id,
        "status": leave.status
    }


@router.post("/leaves/{leave_id}/reject")
def reject_leave(
    leave_id: int,
    decision_data: RejectionRequest,
    current_user: User = Depends(manager_required),
    db: Session = Depends(get_db)
):

    leave = db.query(LeaveRequest).filter(
        LeaveRequest.id == leave_id
    ).first()

    if leave is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Leave request not found"
        )

    employee = db.query(User).filter(
        User.id == leave.user_id,
        User.manager_id == current_user.id
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You cannot decide this employee's request"
        )

    decide_request(
        leave,
        current_user,
        "REJECTED",
        decision_data.comment
    )

    db.commit()
    db.refresh(leave)

    return {
        "message": "Leave rejected successfully",
        "request_id": leave.id,
        "status": leave.status
    }


# ==================================================
# WFH APPROVAL
# ==================================================

@router.post("/wfh/{wfh_id}/approve")
def approve_wfh(
    wfh_id: int,
    decision_data: DecisionRequest | None = None,
    current_user: User = Depends(manager_required),
    db: Session = Depends(get_db)
):

    wfh = db.query(WFHRequest).filter(
        WFHRequest.id == wfh_id
    ).first()

    if wfh is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="WFH request not found"
        )

    employee = db.query(User).filter(
        User.id == wfh.user_id,
        User.manager_id == current_user.id
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You cannot decide this employee's request"
        )

    comment = (
        decision_data.comment
        if decision_data is not None
        else None
    )

    decide_request(
        wfh,
        current_user,
        "APPROVED",
        comment
    )

    db.commit()
    db.refresh(wfh)

    return {
        "message": "WFH approved successfully",
        "request_id": wfh.id,
        "status": wfh.status
    }


@router.post("/wfh/{wfh_id}/reject")
def reject_wfh(
    wfh_id: int,
    decision_data: RejectionRequest,
    current_user: User = Depends(manager_required),
    db: Session = Depends(get_db)
):

    wfh = db.query(WFHRequest).filter(
        WFHRequest.id == wfh_id
    ).first()

    if wfh is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="WFH request not found"
        )

    employee = db.query(User).filter(
        User.id == wfh.user_id,
        User.manager_id == current_user.id
    ).first()

    if employee is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="You cannot decide this employee's request"
        )

    decide_request(
        wfh,
        current_user,
        "REJECTED",
        decision_data.comment
    )

    db.commit()
    db.refresh(wfh)

    return {
        "message": "WFH rejected successfully",
        "request_id": wfh.id,
        "status": wfh.status
    }