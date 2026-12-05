# Cafe Booking System

A secure web application for a café that lets customers register, browse the menu,
build an order, reserve a table, and leave feedback — with an admin role that manages
the menu, oversees and alters orders, and can remove user data, **without ever seeing
customers' personal details**. Built as an individual secure-web-development project
with security considered at every stage of the software development lifecycle (SDLC).

**Author:** Manila Mishra · **Student ID:** 25274571 · National College of Ireland
**Repository:** https://github.com/M-SecLabs/Cafe-Booking-System

---

## 1. Project Overview

The Cafe Booking System is a Flask web application backed by a relational database
(SQLite via the SQLAlchemy ORM). It manages café table reservations, food orders and
customer feedback for two classes of user — **customers** and **administrators** —
while demonstrating secure coding practices across the whole SDLC.

The application's main security focus is **least-privilege access combined with data
minimisation**: customers can only see and manage their own bookings and orders, while
administrators can manage orders and remove user accounts but are **deliberately denied
access to customer personally identifiable information (PII)** such as names and email
addresses. The admin user list shows only a non-identifying label (e.g. *Customer #7*).
All authorization is enforced on the server, not merely hidden in the UI.

## 2. Features

**Customer**
- Self-registration and login (public sign-up creates customers only)
- Browse the café menu
- Add items to a cart and place an order (checkout)
- Reserve a table with date/time conflict checking
- Submit feedback
- Personal dashboard showing the user's own bookings and orders

**Administrator**
- Full menu CRUD (create, read, update, delete menu items)
- Order management: view all orders, change order status, and alter or delete orders
- Delete user accounts and all their associated data (right to erasure)
- View aggregate statistics and feedback
- **Cannot** view customer PII — the admin interface exposes non-identifying references only

Two distinct privilege levels (customer / admin) are enforced server-side.

## 3. Security Objectives and Controls

**Implemented**
- **Password hashing** — passwords stored as salted bcrypt hashes via `Flask-Bcrypt`; never plaintext.
- **SQL-injection prevention** — all database access through the SQLAlchemy ORM with parameterised queries; no raw SQL string building.
- **Cross-site scripting (XSS) prevention** — Jinja2 auto-escaping; user input (e.g. feedback) is rendered as inert escaped text.
- **Role-based access control (RBAC)** — a custom `@role_required` decorator enforces admin/customer separation on the server (returns 403 on violation).
- **Data minimisation / PII protection** — admin views pass only non-identifying fields; customer names and emails are never sent to the admin UI.
- **CSRF protection** — `Flask-WTF` `CSRFProtect` on all state-changing forms; every form carries a CSRF token.
- **Input validation** — centralised server-side validation of username, email format, password strength, and field lengths (`app/validators.py`).
- **Session security** — `Flask-Login` with `session_protection="strong"`; 10-minute idle timeout; cookies set `HttpOnly` and `SameSite=Lax`.
- **Brute-force protection** — `Flask-Limiter` rate-limits login attempts (5 per minute).
- **HTTP security headers** — Content-Security-Policy, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy applied to every response.
- **Safe failure** — generic login error (no user enumeration); custom error pages for 400/403/404/429/500; Werkzeug debugger disabled by default.
- **Logout as POST** — logout is a CSRF-protected POST, not a GET link.
- **Secret/credential hygiene** — secrets and the admin password are read from the environment (`.env`), not hard-coded; `.env` and the database are git-ignored.

**Planned / production hardening**
- Set `SESSION_COOKIE_SECURE=True` and serve over HTTPS in production.
- Remove the development `SECRET_KEY` fallback for production deployment.
- Audit logging of authentication and admin events.

## 4. Project Structure

```
CafeBookingSystem/
├── main.py                 # Application entry point (creates and runs the app)
├── requirements.txt        # Python dependencies
├── pytest.ini              # pytest configuration
├── .env                    # Secrets/config (NOT committed) — see Setup
├── .gitignore
├── instance/
│   └── cafe_booking.db     # SQLite database (created at runtime, git-ignored)
├── app/
│   ├── __init__.py         # App factory: config, extensions, security headers, error handlers, DB seed
│   ├── config.py           # Configuration (session/cookie flags, secret key, DB URI, admin seed vars)
│   ├── models.py           # SQLAlchemy models: User, CafeTable, Booking, MenuItem, Order, OrderItem, Feedback
│   ├── routes.py           # Routes/controllers: auth, main (customer) and admin blueprints
│   ├── decorators.py       # @role_required authorization decorator
│   ├── validators.py       # Centralised server-side input validation
│   ├── static/
│   │   ├── style.css       # Café theme
│   │   └── main.js         # Burger-menu toggle and CSP-safe confirm dialogs
│   └── templates/          # Jinja2 templates
│       ├── base.html, index.html, login.html, register.html
│       ├── dashboard.html, menu.html, cart.html, booking.html, feedback.html
│       ├── admin_dashboard.html, admin_menu.html, admin_menu_form.html
│       ├── admin_orders.html, admin_users.html, admin_feedback.html
│       └── errors/error.html
└── tests/
    ├── conftest.py         # pytest fixtures (isolated temp DB per test)
    └── test_security.py    # 13 functional and security tests
```

- **`app/models.py`** — data layer and password-hashing helpers; cascade deletes implement the right to erasure.
- **`app/routes.py`** — view logic split into an `auth` blueprint (register/login/logout), a `main` blueprint (customer features), and an `admin` blueprint (menu, orders, users, feedback).
- **`app/__init__.py`** — application factory; wires up the database, login manager, bcrypt, CSRF and rate limiter, applies security headers and error handlers, and seeds initial data.

## 5. Setup and Installation

**Prerequisites:** Python 3.11+ and `pip`.

```bash
# 1. Clone the repository
git clone https://github.com/M-SecLabs/Cafe-Booking-System
cd CafeBookingSystem

# 2. Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create a .env file in the project root with:
#    SECRET_KEY=<a-long-random-value>
#    DATABASE_URL=sqlite:///cafe_booking.db
#    ADMIN_USERNAME=admin
#    ADMIN_EMAIL=admin@cafe.local
#    ADMIN_PASSWORD=<a-strong-admin-password>   # admin is seeded only if this is set

# 5. Run the application
python main.py
```

The app starts on **http://127.0.0.1:5001**. The database and seed data are created
automatically on first run. The admin account is seeded only when `ADMIN_PASSWORD`
is present in the environment — it is never created through public registration.

## 6. Usage Guidelines

1. **Register** a customer account at `/register`, then **log in** at `/login`.
2. From the **dashboard**, browse the **menu**, add items to your **cart**, and **checkout** to place an order.
3. Use **Book a table** to reserve a table for a date and time; overlapping reservations are rejected automatically.
4. Submit **feedback** from the feedback page.
5. **Admin users** log in with the seeded admin account to manage the menu, view and alter/delete orders, review feedback, and remove user accounts — without access to customer PII.

## 7. Testing Process

Testing combines **functional testing**, **manual security testing**, and
**Static Application Security Testing (SAST)**:

- **Automated tests** (`pytest`) — a 13-test suite in `tests/test_security.py` covering
  registration and login, wrong-password handling, no user enumeration, bcrypt hashing,
  email and password validation, SQL-injection on login, feedback XSS escaping,
  customer→admin access denial (403), admin access (200), admin→customer-route denial,
  presence of security headers, and confirmation that admin responses contain no customer PII.
  Run with:
  ```bash
  python -m pytest -v
  ```
- **SAST** with **Bandit** scans the Python source for common security issues:
  ```bash
  bandit -r app
  ```
- **Documented manual security tests** (see report, with screenshots): SQL-injection and
  XSS attempts, unauthorised access to admin routes as a customer, CSRF token presence,
  rate-limit (429) on repeated failed logins, session-timeout behaviour, and verification
  that the admin interface exposes no customer PII.

Findings and areas for improvement are recorded in the report's Testing section.

## 8. Dependencies and References

- **Frameworks/libraries:** Flask, Flask-SQLAlchemy, Flask-Login, Flask-Bcrypt,
  Flask-WTF, Flask-Limiter, python-dotenv; Bandit and pytest for testing.
- All third-party components are credited above; application code is the author's own work.
- References are provided in IEEE style in the accompanying project report.
