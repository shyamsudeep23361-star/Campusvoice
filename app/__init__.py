from flask import Flask

from app.config import Config
from app.routes.auth import auth_bp
from app.routes.main import main_bp
from app.services.firebase_service import init_firebase
from app.services.supabase_service import init_supabase


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize external integrations (non-fatal if credentials are not yet set)
    init_firebase(app.config.get("FIREBASE_CREDENTIALS_PATH"))
    init_supabase(
        app.config.get("SUPABASE_URL"),
        app.config.get("SUPABASE_ANON_KEY"),
    )

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)

    return app
