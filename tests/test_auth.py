from app.models import User
from app.security import hash_password


def create_priya(db_session):
    """Create Priya as a test user."""
    priya = User(
        name="Priya Manager",
        email="priya.manager@leavedesk.test",
        password_hash=hash_password("Manager@123"),
        role="manager",
        manager_id=None,
    )

    db_session.add(priya)
    db_session.flush()

    return priya


def test_login_success(client, db_session):
    create_priya(db_session)

    response = client.post(
        "/auth/login",
        json={
            "email": "priya.manager@leavedesk.test",
            "password": "Manager@123",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client, db_session):
    create_priya(db_session)

    response = client.post(
        "/auth/login",
        json={
            "email": "priya.manager@leavedesk.test",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_unknown_email(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@leavedesk.test",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"