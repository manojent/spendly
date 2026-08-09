# Spec: Registration

## Overview

Step 2 turns the existing `/register` page from a static form into a working
account-creation flow. Today `register.html` already renders a complete form
that POSTs to `/register`, but the route is GET-only, so submitting it returns
**405 Method Not Allowed**. This step adds POST handling, server-side
validation, and the two `database/db.py` helpers needed to look up and create a
user. It is the first feature that writes user-supplied data to the database,
so it establishes the project's patterns for input validation, duplicate-email
handling, and password hashing — all of which Step 3 (login/logout) will build
directly on top of.

Sessions are deliberately **out of scope**. There is no `SECRET_KEY` on the app
and no `session` usage anywhere yet; introducing them belongs with Step 3. A
successful registration therefore creates the account and redirects to
`/login`, where the user signs in normally.

---

## Depends on

- **Step 1 — Database setup** (complete). Provides `get_db()`, `init_db()`, and
  the `users` table with its `UNIQUE` constraint on `email`. No part of Step 2
  can proceed without the `users` table existing at app startup.

---

## Routes

- `GET /register` — renders the registration form — **public**
  *(already implemented; the decorator gains `methods=` but behaviour is unchanged)*
- `POST /register` — validates input, creates the user, redirects to `/login` — **public**

Both are served by the existing `register()` view function in `app.py`, whose
decorator changes to `@app.route("/register", methods=["GET", "POST"])`.

No other routes are added, and no stub route is implemented — `/logout`,
`/profile`, and the `/expenses/*` routes remain stubs.

---

## Database changes

**No database changes.**

Verified against `database/db.py` lines 42–48: the `users` table already has
every column this feature needs.

| Column | Type | Constraints | Used by Step 2 |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | assigned on insert |
| `name` | TEXT | NOT NULL | from the `name` form field |
| `email` | TEXT | NOT NULL UNIQUE | from the `email` form field; the UNIQUE constraint is the duplicate-account backstop |
| `password_hash` | TEXT | NOT NULL | werkzeug hash of the `password` field |
| `created_at` | TEXT | NOT NULL DEFAULT (datetime('now')) | left to the column default — do not pass it explicitly |

---

## Templates

**Create:** None.

**Modify:**

- `templates/register.html`
  - Line 20: replace the hardcoded `action="/register"` with
    `action="{{ url_for('register') }}"`. The current hardcoded URL violates the
    `url_for()` rule in CLAUDE.md.
  - Repopulate `name` and `email` on a failed submit via
    `value="{{ name or '' }}"` / `value="{{ email or '' }}"` so a validation
    error does not wipe what the user typed. **Never** repopulate the password.
  - The existing `{% if error %}<div class="auth-error">` block at lines 16–18
    is the error slot — reuse it as-is, do not add a second one.

No template needs to be created and no new CSS is required: `.auth-card`,
`.form-group`, `.form-input`, `.btn-submit`, and `.auth-error` already exist in
`static/css/style.css`.

---

## Files to change

- `app.py` — add `request`, `redirect`, `url_for` to the Flask import; add
  `methods=["GET", "POST"]` to the `/register` decorator; implement the POST
  branch (read form → validate → call db helper → redirect or re-render).
- `database/db.py` — add `get_user_by_email(email)` and
  `create_user(name, email, password)`. `generate_password_hash` is already
  imported at line 10; `check_password_hash` is **not** needed in this step
  (that arrives with login in Step 3).
- `templates/register.html` — `url_for()` fix and value repopulation, per above.
- `conftest.py` — add `app` and `client` fixtures. The existing `temp_db`
  fixture only monkeypatches `DB_PATH`; there is currently no way to make an
  HTTP request in a test.
- `CLAUDE.md` — update the "Implemented vs stub routes" table so `/register`
  reads `GET, POST /register — Implemented`. Also correct line 119, which still
  claims `database/db.py` is empty.

---

## Files to create

- `tests/test_auth.py` — route-level tests for the registration flow (see
  Definition of done).

---

## New dependencies

**No new dependencies.** `flask`, `werkzeug`, `pytest`, and `pytest-flask` in
`requirements.txt` cover everything; `pytest-flask` is already installed and
currently unused.

---

## Rules for implementation

- **No SQLAlchemy or ORMs** — raw `sqlite3` via `get_db()` only.
- **Parameterised queries only** — `?` placeholders, never f-strings or
  `.format()` in SQL.
- **Passwords hashed with werkzeug** — `generate_password_hash` (already
  imported in `database/db.py`). The plaintext password must never be written to
  the database, logged, or passed back to a template.
- **Use CSS variables — never hardcode hex values.** No new CSS is expected; if
  any is unavoidable, use the `:root` tokens (`--danger`, `--danger-light`,
  `--accent`, …) from `static/css/style.css`.
- **All templates extend `base.html`.**
- **No DB logic in route functions** — every query lives in `database/db.py`.
  The route calls helpers and nothing else.
- **Use `url_for()` for every internal link and form action** — no hardcoded paths.
- **Do not implement stub routes** — `/logout`, `/profile`, and `/expenses/*`
  stay as they are.
- **Do not add `SECRET_KEY`, `session`, or `flash()`** — that infrastructure
  arrives in Step 3. Errors surface through the existing
  `render_template(..., error=...)` pattern.
- **Keep the port at 5001.**

### Validation rules

Applied server-side, in this order, re-rendering `register.html` with a single
`error` string on the first failure:

| Rule | Error message |
|---|---|
| `name`, `email`, `password` all present after `.strip()` | "All fields are required." |
| `password` at least 8 characters | "Password must be at least 8 characters." |
| `email` not already in `users` | "An account with that email already exists." |

- Normalise `email` with `.strip().lower()` before both the lookup and the
  insert, so `Rahul@X.com` and `rahul@x.com` cannot both register.
- Normalise `name` with `.strip()`.
- A failed POST re-renders the form with **HTTP 200** (not a redirect).
- Wrap the insert in a `sqlite3.IntegrityError` handler as a race-condition
  backstop, mapping it to the same duplicate-email message. The explicit lookup
  is the primary check; the UNIQUE constraint is the guarantee.

---

## Definition of done

- [ ]  App starts on port 5001 with no errors
- [ ]  `GET /register` still renders the form (regression check)
- [ ]  Submitting the form with valid details creates exactly one row in `users`
- [ ]  The stored `password_hash` is not the plaintext password and validates
      against `check_password_hash`
- [ ]  A successful registration redirects (302) to `/login`
- [ ]  Registering an email that already exists re-renders the form with
      "An account with that email already exists." and creates no second row
- [ ]  Duplicate detection is case-insensitive (`Demo@Spendly.com` is rejected
      against the seeded `demo@spendly.com`)
- [ ]  Submitting an empty form re-renders with "All fields are required."
- [ ]  A password under 8 characters is rejected with the correct message
- [ ]  After a validation error, `name` and `email` are still filled in and the
      password field is empty
- [ ]  The rendered form's action comes from `url_for('register')` — no
      hardcoded `/register` remains in the template
- [ ]  No SQL in `app.py`; both queries live in `database/db.py`
- [ ]  `pytest` passes, including the 9 pre-existing tests in `tests/test_db.py`
