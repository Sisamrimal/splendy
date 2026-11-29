# Spec: Login and Logout

## Overview
Turn the existing `/login` page into a working sign-in flow and replace the
`/logout` stub with a real handler. Today `GET /login` only renders a form whose
`POST` has no handler, and `/logout` returns a raw placeholder string. This step
adds session-based authentication: a user who submits a correct email and
password gets their id and name stored in Flask's signed session cookie. A user
who submits wrong credentials sees a generic error. Logging out clears the
session. The navbar changes to show the signed-in state. Every logged-in feature
after this (profile in Step 4, expenses in Steps 7–9) depends on this session.

## Depends on
- Step 1: Database setup (`get_db()`, `users` table, seeded demo user
  `demo@spendly.com` / `demo123`)
- Step 2: Registration (`get_user_by_email()`, werkzeug-hashed passwords,
  `app.secret_key`, flashed messages rendered on `login.html`)

## Routes
- `GET /login`: render the sign-in form (already exists, keep it). If the user
  is already logged in, redirect to `landing`. Public.
- `POST /login`: verify the credentials. On success, set the session and
  redirect to `landing`. On failure, re-render `login.html` with an error.
  Public.
- `GET /logout`: clear the session, flash "You have been signed out.", and
  redirect to `landing`. Public (safe to hit when already logged out).

`/login` becomes `@app.route("/login", methods=["GET", "POST"])`. `/logout`
replaces the stub. No other new routes. `/profile` stays a Step 4 stub (plain text, no navbar), so login redirects to
the landing page for now; Step 4 can switch it to `profile`.

## Database changes
No database changes. The existing `users` table already holds `email` and
`password_hash`.

New helper in `database/db.py` (no schema change):
- `authenticate_user(email, password)`: look up the user with
  `get_user_by_email()`. Return the `users` row if `check_password_hash` matches,
  otherwise `None`. This keeps password checking out of the route.

## Templates
- **Create:** none
- **Modify:**
  - `templates/login.html`
    - Re-populate the `email` field with the submitted value after an error
      (never re-populate the password)
  - `templates/base.html`
    - Navbar: when `session.user_id` is set, show "Hi, {{ session.user_name }}"
      and a "Sign out" link to `url_for('logout')`. Otherwise show the current
      "Sign in" / "Get started" links.
    - Render flashed messages for pages that don't render them (needed for the
      logout message on `landing.html`), without showing them twice on
      `login.html`

## Files to change
- `app.py`: accept `POST` on `/login`, implement `/logout`, import `session`
  and `authenticate_user`
- `database/db.py`: add `authenticate_user()`
- `templates/login.html`: see Templates
- `templates/base.html`: see Templates
- `static/css/style.css`: style the signed-in navbar greeting (`.nav-user`)
  and a global flash container if one is added, using CSS variables only

## Files to create
- `tests/test_auth.py`: pytest tests for the definition of done, using the
  existing `app` fixture in `tests/conftest.py` (temporary DB, never
  `expense_tracker.db`)

## New dependencies
No new dependencies. Uses `flask.session` and `werkzeug.security.check_password_hash`,
both already available.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only (`?` placeholders), never f-strings or `%` in SQL
- Passwords hashed with werkzeug: verify with `check_password_hash`, never
  compare plaintext
- Use CSS variables, never hardcode hex values
- All templates extend `base.html`
- All DB access lives in `database/db.py`; the route only calls helpers
- Use `url_for()` for every internal link and redirect
- Normalise the submitted email with `.strip().lower()` before lookup
- Don't enforce the 8-character minimum on login (the seeded demo password
  `demo123` is 7 characters)
- Use one generic error for an unknown email, a wrong password, or a blank
  field: "Invalid email or password." Never reveal whether the email exists.
- Call `session.clear()` before setting `session["user_id"]` and
  `session["user_name"]` on login (prevents session fixation)
- Logout uses `session.clear()`
- No `next=` redirect parameter in this step (avoids open-redirect handling)
- Do not implement `/profile`, a `login_required` decorator, or any expense
  routes. Those belong to later steps.
- App must still run on port 5001

## Definition of done
- [ ] `GET /login` renders the form with no errors when logged out
- [ ] Logging in as `demo@spendly.com` / `demo123` redirects to `/` and
      sets `user_id` and `user_name` in the session
- [ ] Login works with different email case or surrounding spaces
      (e.g. ` Demo@Spendly.com `)
- [ ] A user registered via `/register` can log in with their new credentials
- [ ] A wrong password, an unknown email, or a blank field re-renders the form
      with "Invalid email or password." and sets no session
- [ ] After a failed login the email field keeps the submitted value and the
      password field is empty
- [ ] Visiting `GET /login` while logged in redirects to `/`
- [ ] While logged in, the navbar shows the user's name and a "Sign out" link
      instead of "Sign in" / "Get started"
- [ ] `GET /logout` clears the session, redirects to `/`, and shows
      "You have been signed out."
- [ ] `GET /logout` while already logged out redirects to `/` without error
- [ ] `/logout` no longer returns the raw "coming in Step 3" string
- [ ] No hardcoded internal URLs in `login.html` or `base.html`
- [ ] `pytest` passes, including `tests/test_auth.py` and the existing
      `tests/test_registration.py`
- [ ] `python app.py` starts on port 5001 without errors
