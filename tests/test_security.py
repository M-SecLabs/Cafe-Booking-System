"""Automated functional + security tests for the Cafe Booking System."""

from app.models import User


def _register(client, username="alice", email="alice@test.com", password="Password1"):
    return client.post(
        "/register",
        data={"username": username, "email": email, "password": password},
        follow_redirects=True,
    )


def _login(client, email, password):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


# --- Functional: registration and authentication ---

def test_register_then_login_succeeds(client):
    _register(client)
    resp = _login(client, "alice@test.com", "Password1")
    assert resp.status_code == 200
    assert b"Login successful" in resp.data


def test_login_wrong_password_fails(client):
    _register(client)
    resp = _login(client, "alice@test.com", "WrongPass9")
    assert b"Invalid email or password" in resp.data


def test_login_unknown_user_same_message(client):
    # No user enumeration: unknown account gives the same generic message.
    resp = _login(client, "nobody@test.com", "whatever1")
    assert b"Invalid email or password" in resp.data


# --- Security: password storage ---

def test_password_is_hashed(client, app):
    _register(client)
    with app.app_context():
        user = User.query.filter_by(email="alice@test.com").first()
        assert user is not None
        assert user.password_hash != "Password1"
        assert user.password_hash.startswith("$2b$")


# --- Security: input validation ---

def test_invalid_email_rejected(client):
    resp = _register(client, email="bademail")
    assert b"valid email" in resp.data


def test_weak_password_rejected(client):
    resp = _register(client, password="short")
    assert b"at least 8 characters" in resp.data


# --- Security: SQL injection ---

def test_sqli_login_blocked(client):
    resp = _login(client, "' OR '1'='1", "' OR '1'='1")
    assert b"Invalid email or password" in resp.data


# --- Security: stored XSS is escaped ---

def test_feedback_xss_escaped(client):
    _register(client)
    _login(client, "alice@test.com", "Password1")
    client.post("/feedback", data={"message": "<script>alert('x')</script>"},
                follow_redirects=True)
    resp = client.get("/feedback")
    assert b"&lt;script&gt;" in resp.data
    assert b"<script>alert('x')</script>" not in resp.data


# --- Security: authorization / RBAC ---

def test_customer_cannot_access_admin(client):
    _register(client)
    _login(client, "alice@test.com", "Password1")
    assert client.get("/admin/").status_code == 403


def test_admin_can_access_admin(client):
    _login(client, "admin@test.local", "AdminPass123")
    assert client.get("/admin/").status_code == 200


def test_admin_cannot_access_cart(client):
    # Separation of duties: admin cannot use the customer flow.
    _login(client, "admin@test.local", "AdminPass123")
    assert client.get("/cart").status_code == 403


# --- Security: HTTP response headers ---

def test_security_headers_present(client):
    resp = client.get("/")
    assert "Content-Security-Policy" in resp.headers
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"


# --- Security: PII minimisation ---

def test_admin_cannot_see_customer_pii(client):
    _register(client, username="bob", email="secretuser@test.com")
    _login(client, "admin@test.local", "AdminPass123")
    resp = client.get("/admin/users")
    assert resp.status_code == 200
    assert b"secretuser@test.com" not in resp.data
