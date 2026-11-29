import os

import pytest

import app as app_module
import database.db as db_module

DEMO = {"email": "demo@spendly.com", "password": "demo123"}
ERR = "Invalid email or password."
SIGNED_OUT = "You have been signed out."
NEW_USER = {"name": "Asha Rao", "email": "asha@example.com", "password": "strongpass1"}

TEMPLATES_DIR = os.path.join(os.path.dirname(app_module.__file__), "templates")


def login(client, **overrides):
    return client.post("/login", data={**DEMO, **overrides})


def session_data(client):
    with client.session_transaction() as sess:
        return dict(sess)


# ------------------------------------------------------------------ #
# Login                                                               #
# ------------------------------------------------------------------ #

def test_get_login_renders_form_logged_out(client):
    resp = client.get("/login")
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "<form" in html
    assert "auth-error" not in html


def test_demo_login_redirects_and_sets_session(client, db_conn):
    resp = login(client)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")

    demo_id = db_conn.execute(
        "SELECT id FROM users WHERE email = ?", (DEMO["email"],)
    ).fetchone()["id"]
    sess = session_data(client)
    assert sess["user_id"] == demo_id
    assert sess["user_name"] == "Demo User"


@pytest.mark.parametrize("email", [" Demo@Spendly.com ", "DEMO@SPENDLY.COM"])
def test_login_normalises_email(client, email):
    resp = login(client, email=email)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")
    assert "user_id" in session_data(client)


def test_registered_user_can_log_in(client):
    client.post("/register", data=NEW_USER)
    resp = client.post(
        "/login",
        data={"email": NEW_USER["email"], "password": NEW_USER["password"]},
    )
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")
    assert session_data(client)["user_name"] == NEW_USER["name"]


@pytest.mark.parametrize(
    "email,password",
    [
        ("demo@spendly.com", "wrongpass99"),
        ("nobody@example.com", "demo123"),
        ("", "demo123"),
        ("demo@spendly.com", ""),
        ("", ""),
    ],
)
def test_failed_login_shows_generic_error(client, email, password):
    resp = client.post("/login", data={"email": email, "password": password})
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert ERR in html
    assert "not found" not in html.lower()
    assert "no account" not in html.lower()
    assert "user_id" not in session_data(client)


def test_failed_login_repopulates_email_not_password(client):
    resp = login(client, password="wrongpass99")
    html = resp.get_data(as_text=True)
    assert 'value="demo@spendly.com"' in html
    assert "wrongpass99" not in html


def test_get_login_while_logged_in_redirects_to_landing(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 1
        sess["user_name"] = "Demo User"
    resp = client.get("/login")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")


def test_login_clears_previous_session(client):
    with client.session_transaction() as sess:
        sess["stale"] = "x"
    login(client)
    sess = session_data(client)
    assert "stale" not in sess
    assert "user_id" in sess


def test_register_flash_rendered_once_on_login(client):
    resp = client.post("/register", data=NEW_USER, follow_redirects=True)
    html = resp.get_data(as_text=True)
    assert html.count("Account created! Please sign in.") == 1


def test_authenticate_user_helper(app):
    assert db_module.authenticate_user("demo@spendly.com", "demo123") is not None
    assert db_module.authenticate_user(" DEMO@spendly.com ", "demo123") is not None
    assert db_module.authenticate_user("demo@spendly.com", "nope") is None
    assert db_module.authenticate_user("nobody@example.com", "demo123") is None
    assert db_module.authenticate_user("", "") is None


# ------------------------------------------------------------------ #
# Navbar                                                              #
# ------------------------------------------------------------------ #

def test_navbar_logged_in(client):
    login(client)
    html = client.get("/").get_data(as_text=True)
    assert "Hi, Demo User" in html
    assert "Sign out" in html
    assert "Get started" not in html
    assert ">Sign in<" not in html


def test_navbar_logged_out(client):
    html = client.get("/").get_data(as_text=True)
    assert "Sign in" in html
    assert "Get started" in html
    assert "Sign out" not in html


def test_navbar_name_is_escaped(client):
    client.post("/register", data={**NEW_USER, "name": "<b>x</b>"})
    client.post(
        "/login",
        data={"email": NEW_USER["email"], "password": NEW_USER["password"]},
    )
    html = client.get("/").get_data(as_text=True)
    assert "Hi, &lt;b&gt;x&lt;/b&gt;" in html
    assert "Hi, <b>x</b>" not in html


# ------------------------------------------------------------------ #
# Logout                                                              #
# ------------------------------------------------------------------ #

def test_logout_clears_session_and_redirects(client):
    login(client)
    resp = client.get("/logout")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")
    assert "user_id" not in session_data(client)


def test_logout_shows_message_once_on_landing(client):
    login(client)
    resp = client.get("/logout", follow_redirects=True)
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert html.count(SIGNED_OUT) == 1
    assert "auth-success" in html

    assert SIGNED_OUT not in client.get("/").get_data(as_text=True)


def test_logout_when_logged_out(client):
    resp = client.get("/logout")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")


def test_logout_is_not_stub(client):
    resp = client.get("/logout", follow_redirects=True)
    assert "coming in Step 3" not in resp.get_data(as_text=True)


def test_profile_still_stub(client):
    resp = client.get("/profile")
    assert "coming in Step 4" in resp.get_data(as_text=True)


@pytest.mark.parametrize("template", ["login.html", "base.html"])
def test_no_hardcoded_internal_urls(template):
    with open(os.path.join(TEMPLATES_DIR, template), encoding="utf-8") as f:
        source = f.read()
    assert 'href="/' not in source
    assert 'action="/' not in source
