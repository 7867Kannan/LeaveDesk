from app.models import User
from app.security import hash_password
import pytest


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


def get_employee_token(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "arjun@leavedesk.test",
            "password": "Employee@123",
        },
    )

    assert response.status_code == 200

    return response.json()["access_token"]


def test_create_full_day_leave(client, db_session):
    create_employee(db_session)
    token = get_employee_token(client)

    response = client.post(
        "/leaves",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "FULL_DAY",
            "reason": "Personal work",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "PENDING"
    assert response.json()["duration_type"] == "FULL_DAY"


@pytest.mark.parametrize("hours", [1, 2, 3])
def test_create_hours_leave(client, db_session, hours):
    create_employee(db_session)
    token = get_employee_token(client)

    response = client.post(
        "/leaves",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "date": "2026-12-15",
            "leave_type": "SICK",
            "duration_type": "HOURS",
            "hours": hours,
        },
    )

    assert response.status_code == 201
    assert response.json()["hours"] == hours


def test_create_half_day_leave(client, db_session):
    create_employee(db_session)
    token = get_employee_token(client)

    response = client.post(
        "/leaves",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "HALF_DAY",
            "half": "FIRST_HALF",
        },
    )

    assert response.status_code == 201


def test_opposite_half_days_can_coexist(client, db_session):
    create_employee(db_session)
    token = get_employee_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    first_response = client.post(
        "/leaves",
        headers=headers,
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "HALF_DAY",
            "half": "FIRST_HALF",
        },
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/leaves",
        headers=headers,
        json={
            "date": "2026-12-15",
            "leave_type": "SICK",
            "duration_type": "HALF_DAY",
            "half": "SECOND_HALF",
        },
    )

    assert second_response.status_code == 201

    assert first_response.json()["half"] == "FIRST_HALF"
    assert second_response.json()["half"] == "SECOND_HALF"


@pytest.mark.parametrize("hours", [0, 4, 1.5])
def test_invalid_leave_hours(client, db_session, hours):
    create_employee(db_session)
    token = get_employee_token(client)

    response = client.post(
        "/leaves",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "HOURS",
            "hours": hours,
        },
    )

    assert response.status_code == 422


def test_half_day_without_half(client, db_session):
    create_employee(db_session)
    token = get_employee_token(client)

    response = client.post(
        "/leaves",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "HALF_DAY",
        },
    )

    assert response.status_code == 422


def test_full_day_overlap(client, db_session):
    create_employee(db_session)
    token = get_employee_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    first = client.post(
        "/leaves",
        headers=headers,
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "FULL_DAY",
        },
    )

    assert first.status_code == 201

    second = client.post(
        "/leaves",
        headers=headers,
        json={
            "date": "2026-12-15",
            "leave_type": "SICK",
            "duration_type": "HALF_DAY",
            "half": "FIRST_HALF",
        },
    )

    assert second.status_code == 409


def test_cancel_pending_leave(client, db_session):
    create_employee(db_session)
    token = get_employee_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/leaves",
        headers=headers,
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "FULL_DAY",
        },
    )

    assert response.status_code == 201

    leave_id = response.json()["id"]

    cancel_response = client.post(
        f"/leaves/{leave_id}/cancel",
        headers=headers,
    )

    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "CANCELLED"


def test_invalid_date_range_returns_422(client, db_session):
    employee = create_employee(db_session)

    response = client.post(
        "/auth/login",
        json={
            "email": employee.email,
            "password": "Employee@123",
        },
    )

    token = response.json()["access_token"]

    response = client.get(
        "/leaves/me",
        headers={"Authorization": f"Bearer {token}"},
        params={
            "from_date": "2026-12-10",
            "to_date": "2026-12-01",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "from_date cannot be later than to_date"
    )
def test_full_day_leave_cannot_overlap_existing_wfh(client, db_session):
    create_employee(db_session)
    token = get_employee_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    # Step 1: Create a WFH request.
    wfh_response = client.post(
        "/wfh",
        headers=headers,
        json={
            "start_date": "2026-12-14",
            "end_date": "2026-12-15",
            "reason": "Personal work",
        },
    )

    assert wfh_response.status_code == 201
    assert wfh_response.json()["status"] == "PENDING"

    # Step 2: Attempt FULL_DAY leave on an overlapping date.
    leave_response = client.post(
        "/leaves",
        headers=headers,
        json={
            "date": "2026-12-15",
            "leave_type": "CASUAL",
            "duration_type": "FULL_DAY",
            "reason": "Personal work",
        },
    )

    # Step 3: Verify that the request is rejected.
    assert leave_response.status_code == 409

    assert leave_response.json()["detail"] == (
        "Full-day leave cannot overlap with an active WFH request"
    )