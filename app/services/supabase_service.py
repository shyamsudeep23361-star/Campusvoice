
from typing import Any

_supabase_client: Any = None


def init_supabase(url: str | None, key: str | None) -> bool:
    """Initialize the Supabase client if credentials are available."""

    global _supabase_client

    if _supabase_client is not None:
        return True

    if not url or not key:
        return False

    if url.startswith("https://your-project-ref"):
        return False

    from supabase import create_client

    _supabase_client = create_client(url, key)

    return True


def is_supabase_configured() -> bool:
    """Check whether the Supabase client is initialized."""

    return _supabase_client is not None


def get_supabase_client() -> Any:
    """Return the initialized Supabase client."""

    if _supabase_client is None:
        raise RuntimeError(
            "Supabase is not configured. Check SUPABASE_URL "
            "and SUPABASE_SERVICE_ROLE_KEY."
        )

    return _supabase_client
