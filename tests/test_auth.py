from datetime import datetime, timedelta, timezone

from jose import jwt

from app.models import User
from app.security import hash_password, create_access_token
from app.config import SECRET_KEY, ALGORITHM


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


def test_get_current_user(client, db_session):
    priya = create_priya(db_session)

    # Generate a valid token using the actual function signature
    token = create_access_token(priya.id)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == priya.id
    assert data["name"] == "Priya Manager"
    assert data["email"] == "priya.manager@leavedesk.test"
    assert data["role"] == "manager"
    assert data["manager_id"] is None

    # Ensure sensitive password information is not exposed
    assert "password_hash" not in data


def test_expired_token_returns_401(client, db_session):
    priya = create_priya(db_session)

    # Manually create an expired JWT
    expired_token = jwt.encode(
        {
            "sub": str(priya.id),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        },
    )

    assert response.status_code == 401


def test_tampered_token_returns_401(client, db_session):
    priya = create_priya(db_session)

    # First generate a genuinely valid token
    valid_token = create_access_token(priya.id)

    token_parts = valid_token.split(".")

    # Modify the JWT signature
    signature = token_parts[2]

    replacement = "A" if signature[0] != "A" else "B"

    token_parts[2] = replacement + signature[1:]

    tampered_token = ".".join(token_parts)

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {tampered_token}"
        },
    )

    assert response.status_code == 401