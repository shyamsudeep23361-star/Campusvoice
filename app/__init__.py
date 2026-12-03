
from flask import Flask, jsonify

from app.config import Config
from app.extensions import limiter
from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.routes.complaints import complaints_bp
from app.services.firebase_service import init_firebase
from app.services.supabase_service import init_supabase


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application."""

    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize Firebase Authentication
    init_firebase(
        credentials_path=app.config.get("FIREBASE_CREDENTIALS_PATH"),
        credentials_json=app.config.get("FIREBASE_CREDENTIALS_JSON"),
    )

    # Initialize Supabase Database
    init_supabase(
        app.config.get("SUPABASE_URL"),
        app.config.get("SUPABASE_SERVICE_ROLE_KEY"),
    )

    # Initialize Rate Limiter
    limiter.init_app(app)

    # Register application routes
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(complaints_bp)

    @app.errorhandler(429)
    def handle_rate_limit(error):
        return (
            jsonify(
                {
                    "error": "rate_limit_exceeded",
                    "message": "Too many requests. Please try again later.",
                }
            ),
            429,
        )

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' https://www.gstatic.com; "
            "style-src 'self'; "
            "connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';",
        )
        return response

    return app
