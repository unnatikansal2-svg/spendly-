from contextlib import closing

from werkzeug.security import check_password_hash

VALID = {"name": "Asha Rao", "email": "asha@example.com", "password": "secret123"}


def all_users(db):
    with closing(db.get_db()) as conn:
        return conn.execute("SELECT * FROM users").fetchall()


def test_get_register_ok(client):
    assert client.get("/register").status_code == 200


def test_valid_registration_redirects_and_hashes(client, temp_db):
    resp = client.post("/register", data=VALID)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")
    (user,) = all_users(temp_db)
    assert user["password_hash"] != VALID["password"]
    assert check_password_hash(user["password_hash"], VALID["password"])


def test_email_trimmed_and_lowercased(client, temp_db):
    client.post("/register", data={**VALID, "email": "  Foo@Example.COM "})
    assert all_users(temp_db)[0]["email"] == "foo@example.com"


def test_duplicate_email_rejected(client, temp_db):
    client.post("/register", data=VALID)
    resp = client.post("/register", data={**VALID, "email": "ASHA@example.com"})
    assert resp.status_code == 400
    assert "already exists" in resp.get_data(as_text=True)
    assert len(all_users(temp_db)) == 1


def test_demo_email_rejected(client, seeded_db):
    resp = client.post("/register", data={**VALID, "email": "demo@spendly.com"})
    assert resp.status_code == 400
    assert len(all_users(seeded_db)) == 1


def test_invalid_input_rejected(client, temp_db):
    bad = [
        {**VALID, "password": "short"},
        {**VALID, "name": "   "},
        {**VALID, "email": "not-an-email"},
        {**VALID, "email": "@example.com"},
    ]
    for data in bad:
        assert client.post("/register", data=data).status_code == 400
    assert all_users(temp_db) == []


def test_failed_submit_repopulates_but_not_password(client):
    resp = client.post("/register", data={**VALID, "password": "short"})
    html = resp.get_data(as_text=True)
    assert 'value="Asha Rao"' in html
    assert 'value="asha@example.com"' in html
    assert "short" not in html.replace("Password must be at least", "")
