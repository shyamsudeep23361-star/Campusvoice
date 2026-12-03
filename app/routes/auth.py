from functools import wraps
import logging
import re
from flask import Blueprint, g, jsonify, request

from app.extensions import limiter
from app.services.firebase_service import is_firebase_configured, verify_firebase_token
from app.services.supabase_service import get_supabase_client, is_supabase_configured

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

DEPARTMENTS = {
    "CSE": "Computer Science and Engineering",
    "CSDS": "Computer Science and Data Science",
    "CS(ICB)": "Computer Science (IoT, Cybersecurity & Blockchain)",
    "CSD": "Computer Science and Design",
    "ISE": "Information Science and Engineering",
    "AIML": "Artificial Intelligence and Machine Learning",
    "MECH": "Mechanical Engineering",
    "CIVIL": "Civil Engineering",
    "AGRI": "Agricultural Engineering",
    "ECE": "Electronics and Communication Engineering",
}


def require_firebase_auth(fn=None, *, require_verified: bool = True):
    """Decorator that verifies a Firebase ID token from the Authorization header."""

    def decorator(func):
        @wraps(func)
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
                logger.warning("Firebase token verification failed: %s", type(exc).__name__)
                return (
                    jsonify(
                        {
                            "error": "invalid_token",
                            "message": "Invalid or expired Firebase ID token.",
                        }
                    ),
                    401,
                )

            if require_verified and not decoded_token.get("email_verified", False):
                return (
                    jsonify(
                        {
                            "error": "email_not_verified",
                            "message": "Email verification is required to access this resource.",
                        }
                    ),
                    403,
                )

            g.firebase_user = decoded_token
            return func(*args, **kwargs)

        return wrapper

    if fn is not None:
        return decorator(fn)
    return decorator


@auth_bp.route("/me", methods=["GET"])
@limiter.limit("30 per minute")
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


@auth_bp.route("/register-profile", methods=["POST"])
@limiter.limit("5 per minute")
@require_firebase_auth(require_verified=False)
def register_profile():
    """Create a student profile in Supabase for the verified Firebase user."""
    if not is_supabase_configured():
        return jsonify({"error": "database_unavailable", "message": "Database is not configured."}), 503

    firebase_uid = g.firebase_user.get("uid")
    token_email = (g.firebase_user.get("email") or "").strip().lower()
    if not firebase_uid or not token_email:
        return jsonify({"error": "invalid_user", "message": "Verified Firebase user is missing uid or email."}), 401

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "invalid_body", "message": "A valid JSON request body is required."}), 400

    full_name = data.get("full_name")
    usn = data.get("usn")
    phone_number = data.get("phone_number")
    department = data.get("department")

    if not all(isinstance(v, str) for v in (full_name, usn, phone_number, department)):
        return jsonify({"error": "validation_error", "message": "All profile fields must be text."}), 400

    full_name = full_name.strip()
    usn = usn.strip().upper()
    phone_digits = re.sub(r"[\s\-()+]", "", phone_number.strip())
    department = department.strip()

    if not full_name or len(full_name) > 120:
        return jsonify({"error": "validation_error", "message": "Full name is required (max 120 characters)."}), 400

    if not usn or len(usn) > 30:
        return jsonify({"error": "validation_error", "message": "A valid USN is required."}), 400

    if not phone_digits.isdigit() or not (10 <= len(phone_digits) <= 15):
        return jsonify({"error": "validation_error", "message": "Phone number must contain 10 to 15 digits."}), 400

    if department not in DEPARTMENTS:
        return jsonify({"error": "validation_error", "message": "Please select a valid department."}), 400

    try:
        supabase = get_supabase_client()

        existing_uid = (
            supabase.table("student_profiles")
            .select("id")
            .eq("firebase_uid", firebase_uid)
            .limit(1)
            .execute()
        )
        if existing_uid.data:
            return jsonify({"error": "profile_exists", "message": "A profile already exists for this account."}), 409

        existing_usn = (
            supabase.table("student_profiles")
            .select("id")
            .eq("usn", usn)
            .limit(1)
            .execute()
        )
        if existing_usn.data:
            return jsonify({"error": "duplicate_usn", "message": "This USN is already registered."}), 409

        profile_payload = {
            "firebase_uid": firebase_uid,
            "full_name": full_name,
            "usn": usn,
            "phone_number": phone_number.strip(),
            "department": department,
            "email": token_email,
        }

        result = supabase.table("student_profiles").insert(profile_payload).execute()
        if not result.data:
            return jsonify({"error": "insert_failed", "message": "Could not create student profile."}), 500

        profile = result.data[0]
        profile["department_name"] = DEPARTMENTS.get(profile.get("department"), profile.get("department"))
        return jsonify({"message": "Student profile created.", "profile": profile}), 201

    except Exception:
        logger.exception("Student profile creation failed")
        return jsonify({"error": "server_error", "message": "Unable to create student profile."}), 500


@auth_bp.route("/profile", methods=["GET"])
@limiter.limit("30 per minute")
@require_firebase_auth
def get_profile():
    """Return the authenticated student's profile from Supabase."""
    if not is_supabase_configured():
        return jsonify({"error": "database_unavailable", "message": "Database is not configured."}), 503

    firebase_uid = g.firebase_user.get("uid")
    if not firebase_uid:
        return jsonify({"error": "invalid_user", "message": "Invalid user."}), 401

    try:
        supabase = get_supabase_client()
        result = (
            supabase.table("student_profiles")
            .select("id, firebase_uid, full_name, usn, phone_number, department, email, created_at, updated_at")
            .eq("firebase_uid", firebase_uid)
            .limit(1)
            .execute()
        )
        if not result.data:
            return jsonify({"error": "profile_not_found", "message": "Student profile not found."}), 404

        profile = result.data[0]
        profile["department_name"] = DEPARTMENTS.get(profile.get("department"), profile.get("department"))
        return jsonify({"profile": profile}), 200

    except Exception:
        logger.exception("Student profile retrieval failed")
        return jsonify({"error": "server_error", "message": "Unable to retrieve student profile."}), 500
