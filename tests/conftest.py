import os
import sys
import tempfile

import pytest

# Ensure the project root (containing the `app` package) is importable,
# regardless of pytest version or how it is invoked.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db


@pytest.fixture
def app():
    """A fresh app on an isolated temp database for each test.
    CSRF and rate limiting are disabled so the test client can drive forms
    directly; both are verified separately by manual security tests.
    """
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_path}",
        "WTF_CSRF_ENABLED": False,
        "RATELIMIT_ENABLED": False,
        "SECRET_KEY": "test-secret-key",
        "ADMIN_EMAIL": "admin@test.local",
        "ADMIN_USERNAME": "admin",
        "ADMIN_PASSWORD": "AdminPass123",
    })
    yield application

    # Release the SQLAlchemy connection pool so Windows will let us delete
    # the temp database file (on Windows a file still held open cannot be
    # unlinked; POSIX allows it, which is why this only bites on Windows).
    with application.app_context():
        db.session.remove()
        db.engine.dispose()
    os.close(db_fd)
    try:
        os.unlink(db_path)
    except PermissionError:
        # Temp file still locked by the OS; it lives in %TEMP% and will be
        # cleared by Windows. Not a test concern.
        pass


@pytest.fixture
def client(app):
    return app.test_client()
