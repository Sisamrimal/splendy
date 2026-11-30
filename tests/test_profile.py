import os
import re

import pytest

import app as app_module
from app import build_category_breakdown, get_initials

DEMO = {"email": "demo@spendly.com", "password": "demo123"}
ROOT = os.path.dirname(app_module.__file__)
TEMPLATE_PATH = os.path.join(ROOT, "templates", "profile.html")
CSS_PATH = os.path.join(ROOT, "static", "css", "profile.css")
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")


@pytest.fixture
def logged_in(client):
    client.post("/login", data=DEMO)
    return client


def profile_html(client):
    resp = client.get("/profile")
    assert resp.status_code == 200
    return resp.get_data(as_text=True)


# ------------------------------------------------------------------ #
# Auth guard                                                          #
# ------------------------------------------------------------------ #

def test_profile_redirects_when_logged_out(client):
    resp = client.get("/profile")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")


def test_profile_redirect_lands_on_login_form(client):
    resp = client.get("/profile", follow_redirects=True)
    assert resp.status_code == 200
    assert "<form" in resp.get_data(as_text=True)


def test_profile_redirects_after_logout(logged_in):
    logged_in.get("/logout")
    resp = logged_in.get("/profile")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")


def test_profile_ok_when_logged_in(logged_in):
    html = profile_html(logged_in)
    assert "css/profile.css" in html


def test_profile_is_not_stub(logged_in):
    assert "coming in Step 4" not in profile_html(logged_in)


# ------------------------------------------------------------------ #
# Page sections                                                       #
# ------------------------------------------------------------------ #

def test_user_card(logged_in):
    html = profile_html(logged_in)
    assert "profile-avatar" in html
    assert ">DU<" in html
    assert "Demo User" in html
    assert "demo@spendly.com" in html
    assert "Member since" in html


def test_summary_stats(logged_in):
    html = profile_html(logged_in)
    assert html.count('class="profile-stat-value') >= 3
    assert "₹6,349.00" in html
    assert "Shopping" in html


def test_transaction_table(logged_in):
    html = profile_html(logged_in)
    assert "<table" in html
    assert html.count('class="profile-txn-row"') >= 3
    assert "Electricity bill" in html


def test_category_badges_use_classes(logged_in):
    html = profile_html(logged_in)
    for cat in ("food", "shopping", "bills"):
        assert f'class="badge badge-{cat}"' in html


def test_category_breakdown(logged_in):
    html = profile_html(logged_in)
    assert html.count('class="profile-cat-row"') >= 3
    assert "<progress" in html


def test_navbar_logged_in_state(logged_in):
    html = profile_html(logged_in)
    assert "Hi, Demo User" in html
    assert "Sign out" in html
    assert 'href="/profile"' in html
    assert 'aria-current="page"' in html
    assert ">Sign in<" not in html
    assert "Get started" not in html


# ------------------------------------------------------------------ #
# Source rules                                                        #
# ------------------------------------------------------------------ #

def test_template_has_no_hex_or_inline_style():
    with open(TEMPLATE_PATH, encoding="utf-8") as f:
        source = f.read()
    assert not HEX_RE.search(source)
    assert 'style="' not in source
    assert "<style" not in source


def test_profile_css_uses_variables_only():
    with open(CSS_PATH, encoding="utf-8") as f:
        assert not HEX_RE.search(f.read())


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

@pytest.mark.parametrize(
    "name,expected", [("Demo User", "DU"), ("asha", "A"), ("A B C", "AB")]
)
def test_get_initials(name, expected):
    assert get_initials(name) == expected


def test_build_category_breakdown_merges_categories():
    txns = [
        {"category": "Food", "amount": 30.0},
        {"category": "Bills", "amount": 50.0},
        {"category": "Food", "amount": 20.0},
    ]
    result = build_category_breakdown(txns, 100.0)
    assert len(result) == 2
    totals = {c["name"]: c for c in result}
    assert totals["Food"]["amount"] == 50.0
    assert totals["Food"]["pct"] == 50
    assert totals["Bills"]["pct"] == 50


def test_build_category_breakdown_sorts_descending():
    txns = [
        {"category": "Food", "amount": 10.0},
        {"category": "Shopping", "amount": 70.0},
        {"category": "Bills", "amount": 20.0},
    ]
    result = build_category_breakdown(txns, 100.0)
    assert [c["name"] for c in result] == ["Shopping", "Bills", "Food"]


def test_build_category_breakdown_zero_total():
    result = build_category_breakdown([{"category": "Food", "amount": 0.0}], 0)
    assert result[0]["pct"] == 0
