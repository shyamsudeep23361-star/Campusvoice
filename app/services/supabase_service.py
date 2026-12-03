from typing import Any

_supabase_client: Any = None


def init_supabase(url: str | None, key: str | None) -> bool:
    """Initialize the Supabase client if URL and key are provided.

    Returns True if initialized, False otherwise.
    """
    global _supabase_client
    if _supabase_client is not None:
        return True

    if url and key and not url.startswith("https://your-project-ref"):
        from supabase import create_client

        _supabase_client = create_client(url, key)
        return True

    return False


def is_supabase_configured() -> bool:
    """Check whether the Supabase client is initialized."""
    return _supabase_client is not None


def get_supabase_client() -> Any:
    """Return the initialized Supabase client."""
    if _supabase_client is None:
        raise RuntimeError("Supabase is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY.")
    return _supabase_client
