from pathlib import Path

from werkzeug.security import check_password_hash

VALID = {
    "name": "Priya Nair",
    "email": "priya.nair@example.com",
    "password": "password123",
}


def count_users(temp_db):
    conn = temp_db.get_db()
    try:
        return conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
    finally:
        conn.close()


def test_register_get_renders_form(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert b'name="email"' in response.data
    assert b"Create your account" in response.data


def test_register_creates_user(client, temp_db):
    before = count_users(temp_db)
    client.post("/register", data=VALID)

    assert count_users(temp_db) == before + 1
    user = temp_db.get_user_by_email(VALID["email"])
    assert user["name"] == "Priya Nair"


def test_register_hashes_password(client, temp_db):
    client.post("/register", data=VALID)

    user = temp_db.get_user_by_email(VALID["email"])
    assert user["password_hash"] != VALID["password"]
    assert check_password_hash(user["password_hash"], VALID["password"])


def test_register_redirects_to_login(client):
    response = client.post("/register", data=VALID)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_register_stores_email_lowercased(client, temp_db):
    client.post("/register", data={**VALID, "email": "Priya.Nair@Example.COM"})

    user = temp_db.get_user_by_email(VALID["email"])
    assert user["email"] == "priya.nair@example.com"


def test_register_duplicate_email_rejected(client, temp_db):
    before = count_users(temp_db)
    response = client.post(
        "/register", data={**VALID, "email": "demo@spendly.com"}
    )

    assert response.status_code == 200
    assert b"An account with that email already exists." in response.data
    assert count_users(temp_db) == before


def test_register_duplicate_email_is_case_insensitive(client, temp_db):
    before = count_users(temp_db)
    response = client.post(
        "/register", data={**VALID, "email": "Demo@Spendly.com"}
    )

    assert response.status_code == 200
    assert b"An account with that email already exists." in response.data
    assert count_users(temp_db) == before


def test_register_empty_fields_rejected(client, temp_db):
    before = count_users(temp_db)
    response = client.post(
        "/register", data={"name": "", "email": "", "password": ""}
    )

    assert response.status_code == 200
    assert b"All fields are required." in response.data
    assert count_users(temp_db) == before


def test_register_whitespace_only_fields_rejected(client, temp_db):
    before = count_users(temp_db)
    response = client.post(
        "/register", data={"name": "   ", "email": "  ", "password": "        "}
    )

    assert response.status_code == 200
    assert b"All fields are required." in response.data
    assert count_users(temp_db) == before


def test_register_invalid_email_rejected(client, temp_db):
    before = count_users(temp_db)
    response = client.post("/register", data={**VALID, "email": "notanemail"})

    assert response.status_code == 200
    assert b"Please enter a valid email address." in response.data
    assert count_users(temp_db) == before


def test_register_short_password_rejected(client, temp_db):
    before = count_users(temp_db)
    response = client.post("/register", data={**VALID, "password": "short12"})

    assert response.status_code == 200
    assert b"Password must be at least 8 characters." in response.data
    assert count_users(temp_db) == before


def test_register_accepts_exactly_eight_characters(client, temp_db):
    response = client.post("/register", data={**VALID, "password": "12345678"})

    assert response.status_code == 302
    user = temp_db.get_user_by_email(VALID["email"])
    assert check_password_hash(user["password_hash"], "12345678")


def test_register_password_whitespace_preserved(client, temp_db):
    response = client.post("/register", data={**VALID, "password": " spaced1 "})

    assert response.status_code == 302
    user = temp_db.get_user_by_email(VALID["email"])
    assert check_password_hash(user["password_hash"], " spaced1 ")


def test_register_multiple_at_signs_rejected(client, temp_db):
    before = count_users(temp_db)
    response = client.post("/register", data={**VALID, "email": "a@b@example.com"})

    assert response.status_code == 200
    assert b"Please enter a valid email address." in response.data
    assert count_users(temp_db) == before


def test_register_trims_name_and_email(client, temp_db):
    client.post(
        "/register",
        data={**VALID, "name": "  Priya Nair  ", "email": "  PRIYA.NAIR@example.com "},
    )

    user = temp_db.get_user_by_email(VALID["email"])
    assert user["name"] == "Priya Nair"
    assert user["email"] == "priya.nair@example.com"


def test_register_repopulates_name_and_email_on_error(client):
    response = client.post("/register", data={**VALID, "password": "short12"})
    body = response.data.decode()

    assert 'value="Priya Nair"' in body
    assert 'value="priya.nair@example.com"' in body
    assert VALID["password"] not in body
    assert "short12" not in body


def test_register_template_has_no_hardcoded_action():
    template = Path(__file__).resolve().parent.parent / "templates" / "register.html"
    source = template.read_text(encoding="utf-8")

    assert 'action="/register"' not in source
    assert "url_for('register')" in source


def test_get_user_by_email_is_case_insensitive(temp_db):
    temp_db.seed_db()

    assert temp_db.get_user_by_email("DEMO@SPENDLY.COM") is not None
    assert temp_db.get_user_by_email("  demo@spendly.com  ") is not None
    assert temp_db.get_user_by_email("nobody@spendly.com") is None


def test_create_user_returns_id(temp_db):
    user_id = temp_db.create_user("Arjun Iyer", "arjun@example.com", "password123")

    assert isinstance(user_id, int)
    assert temp_db.get_user_by_email("arjun@example.com")["id"] == user_id
