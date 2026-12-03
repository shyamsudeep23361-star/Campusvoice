from flask import Blueprint, jsonify, render_template

from app.services.firebase_service import is_firebase_configured
from app.services.supabase_service import is_supabase_configured

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render the CampusVoice homepage."""
    return render_template("index.html")


@main_bp.route("/health")
def health():
    """Health-check endpoint to verify Flask and integration readiness."""
    return jsonify(
        {
            "status": "ok",
            "service": "campusvoice",
            "integrations": {
                "firebase_configured": is_firebase_configured(),
                "supabase_configured": is_supabase_configured(),
            },
        }
    ), 200
