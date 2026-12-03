from functools import wraps
from flask import Blueprint, g, jsonify, request

from app.services.firebase_service import is_firebase_configured, verify_firebase_token

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def require_firebase_auth(fn):
    """Decorator that verifies a Firebase ID token from the Authorization header."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_firebase_configured():
            return (
                jsonify(
                    {
                        "error": "auth_unavailable",
                        "message": "Firebase Admin SDK is not configured on the server.",
                    }
                ),
                503,
            )

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return (
                jsonify(
                    {
                        "error": "missing_token",
                        "message": "Authorization header must use 'Bearer <token>' format.",
                    }
                ),
                401,
            )

        id_token = auth_header.split(" ", 1)[1].strip()
        if not id_token:
            return (
                jsonify(
                    {
                        "error": "empty_token",
                        "message": "Bearer token cannot be empty.",
                    }
                ),
                401,
            )

        try:
            decoded_token = verify_firebase_token(id_token)
        except Exception as exc:
            return (
                jsonify(
                    {
                        "error": "invalid_token",
                        "message": f"Invalid or expired Firebase ID token: {exc}",
                    }
                ),
                401,
            )

        g.firebase_user = decoded_token
        return fn(*args, **kwargs)

    return wrapper


@auth_bp.route("/me", methods=["GET"])
@require_firebase_auth
def get_current_user():
    """Return the authenticated student's Firebase claims."""
    user = g.firebase_user
    return (
        jsonify(
            {
                "uid": user.get("uid"),
                "email": user.get("email"),
                "email_verified": user.get("email_verified", False),
            }
        ),
        200,
    )
