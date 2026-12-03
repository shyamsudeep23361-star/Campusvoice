
import logging

from flask import Blueprint, g, jsonify, request

from app.extensions import limiter
from app.routes.auth import require_firebase_auth
from app.services.supabase_service import (
    get_supabase_client,
    is_supabase_configured,
)

logger = logging.getLogger(__name__)

complaints_bp = Blueprint(
    "complaints",
    __name__,
    url_prefix="/api/complaints",
)


@complaints_bp.route("", methods=["POST"])
@limiter.limit("10 per minute")
@require_firebase_auth
def create_complaint():
    """Create a complaint for the authenticated student."""

    if not is_supabase_configured():
        return jsonify({"error": "database_unavailable"}), 503

    student_uid = g.firebase_user.get("uid")

    if not student_uid:
        return jsonify({"error": "invalid_user"}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "A valid JSON request body is required."
        }), 400

    title = data.get("title")
    description = data.get("description")
    category = data.get("category")

    if not all(
        isinstance(value, str)
        for value in (title, description, category)
    ):
        return jsonify({
            "error": "Title, description and category must be text."
        }), 400

    title = title.strip()
    description = description.strip()
    category = category.strip()

    if not title or not description or not category:
        return jsonify({
            "error": "All complaint fields are required."
        }), 400

    if len(title) > 150:
        return jsonify({
            "error": "Title must be 150 characters or fewer."
        }), 400

    if len(description) > 5000:
        return jsonify({
            "error": "Description must be 5000 characters or fewer."
        }), 400

    if len(category) > 50:
        return jsonify({
            "error": "Category must be 50 characters or fewer."
        }), 400

    complaint = {
        "student_uid": student_uid,
        "title": title,
        "description": description,
        "category": category,
    }

    try:
        supabase = get_supabase_client()

        result = (
            supabase.table("complaints")
            .insert(complaint)
            .execute()
        )

        if not result.data:
            return jsonify({
                "error": "Complaint could not be created."
            }), 500

        return jsonify({
            "message": "Complaint submitted successfully.",
            "complaint": result.data[0],
        }), 201

    except Exception:
        logger.exception("Complaint submission failed")

        return jsonify({
            "error": "Unable to submit complaint. Please try again."
        }), 500


@complaints_bp.route("", methods=["GET"])
@limiter.limit("30 per minute")
@require_firebase_auth
def get_complaints():
    """Return only complaints belonging to the authenticated student."""

    if not is_supabase_configured():
        return jsonify({"error": "database_unavailable"}), 503

    student_uid = g.firebase_user.get("uid")

    if not student_uid:
        return jsonify({"error": "invalid_user"}), 401

    try:
        supabase = get_supabase_client()

        result = (
            supabase.table("complaints")
            .select("*")
            .eq("student_uid", student_uid)
            .order("created_at", desc=True)
            .execute()
        )

        complaints = result.data or []

        return jsonify({
            "complaints": complaints,
            "count": len(complaints),
        }), 200

    except Exception:
        logger.exception("Complaint retrieval failed")

        return jsonify({
            "error": "Unable to retrieve complaints. Please try again."
        }), 500
