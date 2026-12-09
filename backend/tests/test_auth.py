def register_user(client, email, role="staff"):
    return client.post(
        "/api/auth/signup",
        json={
            "full_name": "Test User",
            "email": email,
            "password": "TestPass123",
            "role": role
        }
    )


def test_staff_signup(client):
    response = register_user(client, "staff_test@medirescue.test")

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "staff"
    assert "access_token" in response.json()


def test_admin_signup(client):
    response = register_user(
        client, "admin_test@medirescue.test", "admin"
    )

    assert response.status_code == 200
    assert response.json()["user"]["role"] == "admin"


def test_login_success(client):
    register_user(client, "login_test@medirescue.test")

    response = client.post(
        "/api/auth/login",
        json={
            "email": "login_test@medirescue.test",
            "password": "TestPass123"
        }
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Login successful"
    assert "access_token" in response.json()


def test_login_wrong_password(client):
    register_user(client, "wrong_password@medirescue.test")

    response = client.post(
        "/api/auth/login",
        json={
            "email": "wrong_password@medirescue.test",
            "password": "WrongPassword"
        }
    )

    assert response.status_code == 401


def test_current_user_endpoint(client):
    signup = register_user(client, "me_test@medirescue.test")
    token = signup.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == "me_test@medirescue.test"


def test_duplicate_email_rejected(client):
    register_user(client, "duplicate@medirescue.test")

    response = register_user(client, "duplicate@medirescue.test")

    assert response.status_code == 409


def test_invalid_email_rejected(client):
    response = register_user(client, "invalid-email")

    assert response.status_code == 400


def test_invalid_role_rejected(client):
    response = register_user(
        client, "invalid_role@medirescue.test", "superuser"
    )

    assert response.status_code == 400
