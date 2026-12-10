from datetime import date

from app.models import User, LeaveRequest
from app.security import hash_password


def create_users(db_session):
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


def create_leave(client, employee_token):
    response = client.post(
        "/leaves",
        headers={"Authorization": f"Bearer {employee_token}"},
        json={
            "date": "2026-12-20",
            "leave_type": "CASUAL",
            "duration_type": "FULL_DAY",
        },
    )

    assert response.status_code == 201
    return response.json()["id"]


def test_employee_cannot_access_manager_route(client, db_session):
    create_users(db_session)

    token = login(
        client,
        "arjun@leavedesk.test",
        "Employee@123",
    )

    response = client.get(
        "/manager/requests",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_manager_approves_leave(client, db_session):
    manager, employee = create_users(db_session)

    employee_token = login(
        client,
        "arjun@leavedesk.test",
        "Employee@123",
    )

    manager_token = login(
        client,
        "priya.manager@leavedesk.test",
        "Manager@123",
    )

    leave_id = create_leave(client, employee_token)

    response = client.post(
        f"/manager/leaves/{leave_id}/approve",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"comment": "Approved"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "APPROVED"


def test_manager_cannot_decide_another_team_request(client, db_session):
    manager, employee = create_users(db_session)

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

    other_leave = LeaveRequest(
        user_id=other_employee.id,
        date=date(2026, 12, 21),
        leave_type="CASUAL",
        duration_type="FULL_DAY",
        status="PENDING",
    )

    db_session.add(other_leave)
    db_session.flush()

    manager_token = login(
        client,
        "priya.manager@leavedesk.test",
        "Manager@123",
    )

    response = client.post(
        f"/manager/leaves/{other_leave.id}/approve",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 403


def test_already_approved_leave_cannot_be_decided_again(
    client, db_session
):
    create_users(db_session)

    employee_token = login(
        client,
        "arjun@leavedesk.test",
        "Employee@123",
    )

    manager_token = login(
        client,
        "priya.manager@leavedesk.test",
        "Manager@123",
    )

    leave_id = create_leave(client, employee_token)

    headers = {"Authorization": f"Bearer {manager_token}"}

    first = client.post(
        f"/manager/leaves/{leave_id}/approve",
        headers=headers,
    )

    assert first.status_code == 200

    second = client.post(
        f"/manager/leaves/{leave_id}/approve",
        headers=headers,
    )

    assert second.status_code == 409


def test_manager_rejects_leave(client, db_session):
    create_users(db_session)

    employee_token = login(
        client,
        "arjun@leavedesk.test",
        "Employee@123",
    )

    manager_token = login(
        client,
        "priya.manager@leavedesk.test",
        "Manager@123",
    )

    leave_id = create_leave(client, employee_token)

    headers = {"Authorization": f"Bearer {manager_token}"}

    invalid = client.post(
        f"/manager/leaves/{leave_id}/reject",
        headers=headers,
        json={"comment": "No"},
    )

    assert invalid.status_code == 422

    valid = client.post(
        f"/manager/leaves/{leave_id}/reject",
        headers=headers,
        json={"comment": "Insufficient leave balance"},
    )

    assert valid.status_code == 200
    assert valid.json()["status"] == "REJECTED"