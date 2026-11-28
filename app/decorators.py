from functools import wraps

from flask import abort
from flask_login import current_user


def role_required(*roles):
    """Restrict a view to users whose role is in ``roles``.

    Use together with ``@login_required`` (which handles the
    unauthenticated case). An authenticated user without a permitted
    role receives 403 Forbidden. Authorization is enforced on the
    server, so hiding a link in the UI is never relied upon for security.
    """
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped_view
    return decorator
