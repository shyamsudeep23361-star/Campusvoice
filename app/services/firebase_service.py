import json
import logging
import os

logger = logging.getLogger(__name__)

_firebase_app = None
_firebase_configured = False


def init_firebase(
    credentials_path: str | None = None,
    credentials_json: str | None = None,
) -> bool:
    """Initialize Firebase Admin SDK from JSON env var or local file path.

    Returns True if initialized, False if credentials are missing or invalid.
    """
    global _firebase_app, _firebase_configured
    if _firebase_configured:
        return True

    cred_source = None
    if credentials_json and credentials_json.strip():
        try:
            cred_source = json.loads(credentials_json)
            if not isinstance(cred_source, dict):
                logger.error("Invalid FIREBASE_CREDENTIALS_JSON: expected a JSON object.")
                return False
        except ValueError:
            logger.error("Invalid FIREBASE_CREDENTIALS_JSON: malformed JSON.")
            return False
    elif credentials_path and os.path.isfile(credentials_path):
        cred_source = credentials_path
    else:
        return False

    import firebase_admin
    from firebase_admin import credentials

    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        _firebase_configured = True
        return True

    cred = credentials.Certificate(cred_source)
    _firebase_app = firebase_admin.initialize_app(cred)
    _firebase_configured = True
    return True


def is_firebase_configured() -> bool:
    """Check whether Firebase Admin SDK has been initialized."""
    return _firebase_configured


def verify_firebase_token(id_token: str) -> dict:
    """Verify a Firebase ID token and return the decoded token claims."""
    if not is_firebase_configured():
        raise RuntimeError("Firebase is not configured. Set FIREBASE_CREDENTIALS_PATH.")
    from firebase_admin import auth

    return auth.verify_id_token(id_token, check_revoked=True)
