import os

_firebase_app = None
_firebase_configured = False


def init_firebase(credentials_path: str | None = None) -> bool:
    """Initialize Firebase Admin SDK if credentials are available.

    Returns True if initialized, False if credentials are not configured.
    """
    global _firebase_app, _firebase_configured
    if _firebase_configured:
        return True

    if not credentials_path or not os.path.isfile(credentials_path):
        return False

    import firebase_admin
    from firebase_admin import credentials

    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        _firebase_configured = True
        return True

    cred = credentials.Certificate(credentials_path)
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

    return auth.verify_id_token(id_token)
