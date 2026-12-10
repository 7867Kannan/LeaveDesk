import csv
import io

from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, LeaveRequest, WFHRequest
from app.dependencies import get_current_user


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


CSV_HEADER = [
    "date",
    "request_type",
    "leave_type",
    "duration_type",
    "half",
    "hours",
    "days_counted",
    "status",
    "reason",
    "decided_by",
    "decided_at"
]


def count_working_days(start_date, end_date):
    """Count weekdays between two dates, inclusive."""

    count = 0
    current = start_date

    while current <= end_date:

        if current.weekday() < 5:
            count += 1

        current += timedelta(days=1)

    return count


def calculate_leave_days(leave):

    if leave.duration_type == "FULL_DAY":
        return 1.0

    if leave.duration_type == "HALF_DAY":
        return 0.5

    if leave.duration_type == "HOURS":
        return leave.hours / 8

    return 0.0


@router.get("/leaves")
def download_leave_report(
    employee_id: int | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    # Calculate the six-calendar-month report window
    today = date.today()
    from_date = today - relativedelta(months=6)

    # Determine whose report is requested
    target_user = current_user

    if employee_id is not None:

        if current_user.role != "manager":
            raise HTTPException(
                status_code=403,
                detail="Employees can only download their own report"
            )

        target_user = db.query(User).filter(
            User.id == employee_id,
            User.manager_id == current_user.id
        ).first()

        if target_user is None:
            raise HTTPException(
                status_code=403,
                detail="You can only download reports of your direct reports"
            )

    # Fetch leave requests within the report window
    leaves = db.query(LeaveRequest).filter(
        LeaveRequest.user_id == target_user.id,
        LeaveRequest.date >= from_date,
        LeaveRequest.date <= today
    ).all()

    # Fetch WFH requests overlapping the report window
    wfh_requests = db.query(WFHRequest).filter(
        WFHRequest.user_id == target_user.id,
        WFHRequest.start_date <= today,
        WFHRequest.end_date >= from_date
    ).all()

    rows = []

    approved_leave_days = 0.0
    approved_wfh_days = 0
    pending_count = 0
    rejected_count = 0

    # Process leave requests
    for leave in leaves:

        days = calculate_leave_days(leave)

        if leave.status == "APPROVED":
            approved_leave_days += days

        if leave.status == "PENDING":
            pending_count += 1

        if leave.status == "REJECTED":
            rejected_count += 1

        rows.append([
            leave.date.isoformat(),
            "LEAVE",
            leave.leave_type,
            leave.duration_type,
            leave.half or "",
            leave.hours if leave.hours is not None else "",
            f"{days:.2f}",
            leave.status,
            leave.reason or "",
            leave.decider.email if leave.decider else "",
            leave.decided_at.isoformat() if leave.decided_at else ""
        ])

    # Process WFH requests
    for wfh in wfh_requests:

        # Restrict dates to the report window
        start = max(wfh.start_date, from_date)
        end = min(wfh.end_date, today)

        # Create one CSV row for every working day
        current = start

        while current <= end:

            if current.weekday() < 5:

                if wfh.status == "APPROVED":
                    approved_wfh_days += 1

                rows.append([
                    current.isoformat(),
                    "WFH",
                    "",
                    "",
                    "",
                    "",
                    "1.00",
                    wfh.status,
                    wfh.reason or "",
                    wfh.decider.email if wfh.decider else "",
                    wfh.decided_at.isoformat() if wfh.decided_at else ""
                ])

            current += timedelta(days=1)

        # Count requests, not individual WFH days
        if wfh.status == "PENDING":
            pending_count += 1

        if wfh.status == "REJECTED":
            rejected_count += 1

    # Sort all rows oldest first
    rows.sort(key=lambda row: row[0])

    # Generate CSV content
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(CSV_HEADER)

    for row in rows:
        writer.writerow(row)

    # Add blank line and summary
    writer.writerow([])

    writer.writerow([
        "Summary",
        "Value"
    ])

    writer.writerow([
        "Total APPROVED leave days",
        f"{approved_leave_days:.2f}"
    ])

    writer.writerow([
        "Total APPROVED WFH days",
        approved_wfh_days
    ])

    writer.writerow([
        "PENDING requests",
        pending_count
    ])

    writer.writerow([
        "REJECTED requests",
        rejected_count
    ])

    # Create downloadable filename
    filename = (
        f"leave_report_{target_user.email}_"
        f"{from_date.isoformat()}_{today.isoformat()}.csv"
    )

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            )
        }
    )