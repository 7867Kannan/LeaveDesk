import csv
import io
from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

from app.models import User, LeaveRequest, WFHRequest
from app.security import hash_password


def create_employee(db_session):
    employee = User(
        name="Arjun Employee",
        email="arjun@leavedesk.test",
        password_hash=hash_password("Employee@123"),
        role="employee",
        manager_id=None,
    )

    db_session.add(employee)
    db_session.flush()

    return employee


def create_manager_and_employee(db_session):
    manager = User(
        name="Priya Manager",
        email="priya.manager@leavedesk.test",
        password_hash=hash_password("Manager@123"),
        role="manager",
        manager_id=None,
    )

    db_session.add(manager)
    db_session.flush()

    employee = User(
        name="Arjun Employee",
        email="arjun@leavedesk.test",
        password_hash=hash_password("Employee@123"),
        role="employee",
        manager_id=manager.id,
    )

    db_session.add(employee)
    db_session.flush()

    return manager, employee


def login(client, email, password):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_report_csv_header_and_summary(client, db_session):
    employee = create_employee(db_session)

    today = date.today()

    db_session.add_all([
        LeaveRequest(
            user_id=employee.id,
            date=today - timedelta(days=2),
            leave_type="CASUAL",
            duration_type="FULL_DAY",
            status="APPROVED",
        ),
        LeaveRequest(
            user_id=employee.id,
            date=today - timedelta(days=1),
            leave_type="SICK",
            duration_type="HALF_DAY",
            half="FIRST_HALF",
            status="PENDING",
        ),
        LeaveRequest(
            user_id=employee.id,
            date=today,
            leave_type="EARNED",
            duration_type="FULL_DAY",
            status="REJECTED",
        ),
        WFHRequest(
            user_id=employee.id,
            start_date=today,
            end_date=today,
            status="APPROVED",
        ),
    ])

    db_session.flush()

    token = login(
        client,
        "arjun@leavedesk.test",
        "Employee@123",
    )

    response = client.get(
        "/reports/leaves",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "leave_report_" in response.headers["content-disposition"]

    rows = list(csv.reader(io.StringIO(response.text)))

    expected_header = [
        "date", "request_type", "leave_type",
        "duration_type", "half", "hours",
        "days_counted", "status", "reason",
        "decided_by", "decided_at",
    ]

    assert rows[0] == expected_header

    assert ["Total APPROVED leave days", "1.00"] in rows
    assert ["PENDING requests", "1"] in rows
    assert ["REJECTED requests", "1"] in rows


def test_empty_report(client, db_session):
    create_employee(db_session)

    token = login(
        client,
        "arjun@leavedesk.test",
        "Employee@123",
    )

    response = client.get(
        "/reports/leaves",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    rows = list(csv.reader(io.StringIO(response.text)))

    assert rows[0][0] == "date"
    assert ["Total APPROVED leave days", "0.00"] in rows
    assert ["Total APPROVED WFH days", "0"] in rows
    assert ["PENDING requests", "0"] in rows
    assert ["REJECTED requests", "0"] in rows


def test_manager_can_download_direct_report(client, db_session):
    manager, employee = create_manager_and_employee(db_session)

    token = login(
        client,
        "priya.manager@leavedesk.test",
        "Manager@123",
    )

    response = client.get(
        f"/reports/leaves?employee_id={employee.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


def test_manager_cannot_download_another_team_report(client, db_session):
    manager, employee = create_manager_and_employee(db_session)

    other_manager = User(
        name="Other Manager",
        email="other.manager@leavedesk.test",
        password_hash=hash_password("Manager@123"),
        role="manager",
        manager_id=None,
    )

    db_session.add(other_manager)
    db_session.flush()

    other_employee = User(
        name="Other Employee",
        email="other.employee@leavedesk.test",
        password_hash=hash_password("Employee@123"),
        role="employee",
        manager_id=other_manager.id,
    )

    db_session.add(other_employee)
    db_session.flush()

    token = login(
        client,
        "priya.manager@leavedesk.test",
        "Manager@123",
    )

    response = client.get(
        f"/reports/leaves?employee_id={other_employee.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403

def test_report_includes_six_month_boundary_and_excludes_older_records(
    client, db_session
):
    employee = create_employee(db_session)

    today = date.today()
    boundary_date = today - relativedelta(months=6)
    older_date = boundary_date - timedelta(days=1)

    db_session.add_all([
        LeaveRequest(
            user_id=employee.id,
            date=boundary_date,
            leave_type="CASUAL",
            duration_type="FULL_DAY",
            status="APPROVED",
        ),
        LeaveRequest(
            user_id=employee.id,
            date=older_date,
            leave_type="SICK",
            duration_type="FULL_DAY",
            status="APPROVED",
        ),
    ])

    db_session.flush()

    token = login(
        client,
        "arjun@leavedesk.test",
        "Employee@123",
    )

    response = client.get(
        "/reports/leaves",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    rows = list(csv.reader(io.StringIO(response.text)))

    report_dates = [
        row[0]
        for row in rows[1:]
        if row and row[0] in {
            boundary_date.isoformat(),
            older_date.isoformat(),
        }
    ]

    assert boundary_date.isoformat() in report_dates
    assert older_date.isoformat() not in report_dates