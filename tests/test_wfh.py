from app.models import User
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


def get_token(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "arjun@leavedesk.test",
            "password": "Employee@123",
        },
    )

    assert response.status_code == 200
    return response.json()["access_token"]


def test_create_wfh(client, db_session):
    create_employee(db_session)
    token = get_token(client)

    response = client.post(
        "/wfh",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "start_date": "2026-12-14",
            "end_date": "2026-12-15",
            "reason": "Personal work",
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "PENDING"


def test_wfh_more_than_two_working_days(client, db_session):
    create_employee(db_session)
    token = get_token(client)

    response = client.post(
        "/wfh",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "start_date": "2026-12-14",
            "end_date": "2026-12-16",
        },
    )

    assert response.status_code == 422


def test_wfh_invalid_date_range(client, db_session):
    create_employee(db_session)
    token = get_token(client)

    response = client.post(
        "/wfh",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "start_date": "2026-12-16",
            "end_date": "2026-12-14",
        },
    )

    assert response.status_code == 422


def test_overlapping_wfh_requests(client, db_session):
    create_employee(db_session)
    token = get_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    first = client.post(
        "/wfh",
        headers=headers,
        json={
            "start_date": "2026-12-14",
            "end_date": "2026-12-15",
        },
    )

    assert first.status_code == 201

    second = client.post(
        "/wfh",
        headers=headers,
        json={
            "start_date": "2026-12-15",
            "end_date": "2026-12-16",
        },
    )

    assert second.status_code == 409


def test_wfh_overlapping_full_day_leave(client, db_session):
    create_employee(db_session)
    token = get_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    leave = client.post(
        "/leaves",
        headers=headers,
        json={
            "date": "2026-12-14",
            "leave_type": "CASUAL",
            "duration_type": "FULL_DAY",
        },
    )

    assert leave.status_code == 201

    response = client.post(
        "/wfh",
        headers=headers,
        json={
            "start_date": "2026-12-14",
            "end_date": "2026-12-15",
        },
    )

    assert response.status_code == 409


def test_cancel_pending_wfh(client, db_session):
    create_employee(db_session)
    token = get_token(client)

    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/wfh",
        headers=headers,
        json={
            "start_date": "2026-12-14",
            "end_date": "2026-12-15",
        },
    )

    assert response.status_code == 201

    wfh_id = response.json()["id"]

    cancel = client.post(
        f"/wfh/{wfh_id}/cancel",
        headers=headers,
    )

    assert cancel.status_code == 200
    assert cancel.json()["status"] == "CANCELLED"