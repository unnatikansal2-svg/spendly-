DEMO = {"email": "demo@spendly.com", "password": "demo123"}
ERROR = "Invalid email or password."


def login(client, **data):
    return client.post("/login", data=data)


def session_user_id(client):
    with client.session_transaction() as sess:
        return sess.get("user_id")


def test_login_page_renders(client):
    resp = client.get("/login")
    assert resp.status_code == 200
    assert 'action="/login"' in resp.get_data(as_text=True)


def test_valid_login_redirects_and_sets_session(client, seeded_db):
    resp = login(client, **DEMO)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/profile")
    assert session_user_id(client) is not None


def test_email_is_normalised(client, seeded_db):
    resp = login(client, email="  DEMO@Spendly.com ", password="demo123")
    assert resp.status_code == 302


def test_wrong_password(client, seeded_db):
    resp = login(client, email=DEMO["email"], password="wrong-password")
    assert resp.status_code == 401
    assert ERROR in resp.get_data(as_text=True)
    assert session_user_id(client) is None


def test_unknown_email_same_error(client, seeded_db):
    resp = login(client, email="nobody@example.com", password="whatever1")
    assert resp.status_code == 401
    assert ERROR in resp.get_data(as_text=True)
    assert session_user_id(client) is None


def test_email_repopulated_password_not_echoed(client, seeded_db):
    resp = login(client, email=DEMO["email"], password="wrong-password")
    html = resp.get_data(as_text=True)
    assert 'value="demo@spendly.com"' in html
    assert "wrong-password" not in html


def test_empty_post_is_401_not_500(client, seeded_db):
    resp = client.post("/login", data={})
    assert resp.status_code == 401


def test_registered_user_can_login(client, temp_db):
    client.post(
        "/register",
        data={"name": "Ann", "email": "ann@example.com", "password": "password1"},
    )
    resp = login(client, email="ann@example.com", password="password1")
    assert resp.status_code == 302
    assert session_user_id(client) is not None


def test_navbar_logged_out(client):
    html = client.get("/").get_data(as_text=True)
    assert "Sign in" in html
    assert "Get started" in html
    assert "Sign out" not in html


def test_navbar_logged_in(client, seeded_db):
    login(client, **DEMO)
    html = client.get("/").get_data(as_text=True)
    assert "Demo User" in html
    assert "Sign out" in html
    assert "Get started" not in html


def test_login_page_redirects_when_logged_in(client, seeded_db):
    login(client, **DEMO)
    resp = client.get("/login")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/profile")


def test_logout_clears_session(client, seeded_db):
    login(client, **DEMO)
    resp = client.get("/logout")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")
    assert session_user_id(client) is None
    assert "Sign out" not in client.get("/").get_data(as_text=True)


def test_logout_when_logged_out(client):
    resp = client.get("/logout")
    assert resp.status_code == 302


def test_stale_session_user_is_logged_out(client, seeded_db):
    with client.session_transaction() as sess:
        sess["user_id"] = 99999
    assert "Sign out" not in client.get("/").get_data(as_text=True)
    assert client.get("/login").status_code == 200


def test_tampered_cookie_is_logged_out(client, seeded_db):
    client.set_cookie("session", "garbage.value.here")
    assert "Sign out" not in client.get("/").get_data(as_text=True)


def test_login_discards_existing_session_data(client, seeded_db):
    with client.session_transaction() as sess:
        sess["junk"] = "x"
    login(client, **DEMO)
    with client.session_transaction() as sess:
        assert "junk" not in sess


def test_next_param_is_ignored(client, seeded_db):
    resp = client.post("/login?next=http://evil.com", data=DEMO)
    assert resp.headers["Location"].endswith("/profile")
    assert "evil.com" not in resp.headers["Location"]


def test_user_name_is_escaped_in_navbar(client, temp_db):
    temp_db.create_user("<script>x</script>", "xss@example.com", "password1")
    login(client, email="xss@example.com", password="password1")
    html = client.get("/").get_data(as_text=True)
    assert "<script>x</script>" not in html
    assert "&lt;script&gt;" in html


def test_get_user_by_id(seeded_db):
    demo = seeded_db.get_user_by_email("demo@spendly.com")
    assert seeded_db.get_user_by_id(demo["id"])["email"] == "demo@spendly.com"
    assert seeded_db.get_user_by_id(99999) is None
