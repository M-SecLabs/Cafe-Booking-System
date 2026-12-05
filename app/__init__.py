from flask import Flask, render_template
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_wtf import CSRFProtect
from flask_wtf.csrf import CSRFError
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

# Load environment variables before importing Config
load_dotenv()

from app.config import Config


bcrypt = Bcrypt()
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, storage_uri="memory://")
login_manager.login_view = "auth.login"
login_manager.session_protection = "strong"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from app.routes import auth_bp, main_bp, admin_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)

    @app.after_request
    def set_security_headers(response):
        # Defence-in-depth HTTP response headers.
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'"
        )
        return response

    @app.errorhandler(429)
    def too_many_requests(e):
        return render_template("errors/error.html", code=429,
                               message="Too many attempts. Please wait a minute and try again."), 429

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("errors/error.html", code=400,
                               message="The request could not be processed."), 400

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        return render_template("errors/error.html", code=400,
                               message="The form could not be submitted: invalid or missing CSRF token."), 400

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/error.html", code=403,
                               message="You do not have permission to access this page."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/error.html", code=404,
                               message="The page you requested was not found."), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/error.html", code=500,
                               message="An unexpected error occurred. Please try again later."), 500

    with app.app_context():
        db.create_all()
        seed_data(app)

    return app


def seed_data(app):
    """Create initial tables, menu items and the admin account (idempotent)."""
    from app.models import CafeTable, MenuItem, User

    if CafeTable.query.count() == 0:
        db.session.add_all([
            CafeTable(table_number=1, seats=2),
            CafeTable(table_number=2, seats=2),
            CafeTable(table_number=3, seats=4),
            CafeTable(table_number=4, seats=4),
            CafeTable(table_number=5, seats=6),
        ])

    if MenuItem.query.count() == 0:
        db.session.add_all([
            MenuItem(name="Espresso", description="Strong single-shot coffee", price=3.50),
            MenuItem(name="Cappuccino", description="Espresso with steamed milk", price=4.50),
            MenuItem(name="Croissant", description="Freshly baked butter croissant", price=3.00),
            MenuItem(name="Club Sandwich", description="Chicken, lettuce, tomato and cheese", price=8.50),
            MenuItem(name="Pasta Alfredo", description="Creamy pasta with parmesan", price=10.50),
        ])

    # Seed one admin account from .env (only if a password is configured).
    admin_password = app.config.get("ADMIN_PASSWORD")
    admin_email = app.config.get("ADMIN_EMAIL")
    if admin_password and not User.query.filter_by(email=admin_email).first():
        admin = User(
            username=app.config.get("ADMIN_USERNAME", "admin"),
            email=admin_email,
            role="admin",
        )
        admin.set_password(admin_password)
        db.session.add(admin)

    db.session.commit()
