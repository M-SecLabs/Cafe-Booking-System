# Cafe Booking System

A secure web application for a café that lets customers register, browse the menu,
build an order, and reserve a table — with an admin role that manages the menu and
oversees bookings and orders. Built as an individual secure-web-development project
with security considered at every stage of the software development lifecycle.

**Author:** Manila Mishra · **Student ID:** 25274571 · National College of Ireland
**Repository:** https://github.com/M-SecLabs/Cafe-Booking-System

---

## 1. Project Overview

The Cafe Booking System is a Flask web application backed by a relational database.
Its primary purpose is to manage café table reservations and food orders for two
classes of user — **customers** and **administrators** — while demonstrating secure
coding practices such as hashed credentials, server-side authorization, CSRF
protection, and input validation.

The application's main security focus is **protecting user accounts and enforcing
least-privilege access**: customers can only see and manage their own bookings and
orders, while administrative functions (menu management, viewing all reservations)
are restricted to admin accounts and enforced on the server, not just hidden in the UI.

## 2. Features and Security Objectives

**Functional features**
- User registration and login
- Role-based accounts: **customer** and **admin** (two privilege levels)
- Browse the café menu
- Add items to a cart and place an order (checkout)
- Reserve a table with date/time conflict checking
- Personal dashboard showing the user's own bookings and orders
- **Admin:** create, read, update and delete menu items (full CRUD); view all bookings/orders

**Security objectives**
- Store only salted password hashes, never plaintext
- Prevent SQL injection through an ORM (no string-built queries)
- Enforce authentication and role-based authorization on the server
- Protect all state-changing forms against CSRF
- Validate and sanitise all user input
- Fail safely with generic error messages (no information leakage)

## 3. Project Structure

```
CafeBookingSystem/
├── main.py                 # Application entry point (creates and runs the app)
├── requirements.txt        # Python dependencies
├── .env                    # Secrets/config (NOT committed) — SECRET_KEY, DATABASE_URL
├── .gitignore
├── instance/
│   └── cafe_booking.db     # SQLite database (created at runtime)
└── app/
    ├── __init__.py         # App factory: config, extensions, blueprints, DB seed
    ├── config.py           # Configuration (cookie flags, secret key, DB URI)
    ├── models.py           # SQLAlchemy models: User, CafeTable, Booking, MenuItem, Order, OrderItem
    ├── routes.py           # Routes/controllers for auth and main blueprints
    ├── static/
    │   └── style.css
    └── templates/          # Jinja2 templates (base, login, register, menu, booking, cart, dashboard)
```

- **`app/models.py`** defines the data layer and the password-hashing helpers.
- **`app/routes.py`** holds the view logic, split into an `auth` blueprint (register/login/logout)
  and a `main` blueprint (dashboard, menu, cart, booking, checkout).
- **`app/__init__.py`** is the application factory; it wires up the database, login manager
  and password hasher, and seeds initial tables and menu items.

## 4. Setup and Installation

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

# 5. Run the application
python main.py
```

The app starts on **http://127.0.0.1:5001**. The database and seed data
(tables and menu items) are created automatically on first run.

## 5. Usage Guidelines

1. **Register** a customer account at `/register`, then **log in** at `/login`.
2. From the **dashboard**, browse the **menu**, add items to your **cart**, and **checkout**
   to place an order.
3. Use **Book a table** to reserve a table for a date and time; overlapping reservations
   are rejected automatically.
4. **Admin users** additionally get a menu-management area to add, edit and remove menu items,
   and can view all customer bookings and orders. (Admin accounts are created by seeding, not
   through public registration — public sign-up only creates customers.)

## 6. Security Improvements

**Implemented**
- **Password hashing** — passwords are stored as bcrypt hashes (salted) via `flask-bcrypt`.
- **SQL-injection prevention** — all database access goes through the SQLAlchemy ORM with
  parameterised queries; no raw SQL string concatenation.
- **Session security** — `flask-login` manages sessions; cookies are `HttpOnly` and `SameSite=Lax`.
- **Authentication hardening** — login returns a single generic message, preventing
  username/email enumeration.
- **Access control** — protected routes require authentication (`@login_required`).

**Planned / in progress** (tracked in the requirements table, Appendix)
- Role-based authorization (admin vs customer) enforced server-side
- CSRF protection on all forms (`Flask-WTF`)
- Strengthened input validation (email format, password strength, length limits)
- Security headers (Content-Security-Policy, X-Frame-Options)
- Brute-force protection / rate limiting on login
- Audit logging of authentication events
- `SESSION_COOKIE_SECURE=True` and removal of the development secret-key fallback for production

## 7. Testing Process

Testing combines **functional testing** (verifying features behave correctly) and
**Static Application Security Testing (SAST)**:

- **Functional tests** (`pytest`) cover registration, login/logout, access control, and CRUD.
- **SAST** with **Bandit** scans the Python source for common security issues.
- **Three documented security tests** (see report): (1) SQL-injection attempt on the login form,
  (2) unauthorised access to an admin route as a customer, (3) CSRF/invalid-session handling.

A summary of findings and any areas for improvement is recorded in the report's Testing section.

## 8. Contributions and References

- **Frameworks/libraries:** Flask, Flask-SQLAlchemy, Flask-Login, Flask-Bcrypt, python-dotenv,
  Flask-WTF (planned), Flask-Limiter (planned), Bandit, pytest.
- All third-party components are credited above; application code is the author's own work.
- References are provided in IEEE style in the accompanying project report.
