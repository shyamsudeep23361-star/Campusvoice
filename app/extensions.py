from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Rate limit by client IP (never trust unverified UID or email from request body).
limiter = Limiter(key_func=get_remote_address)
