from functools import wraps
import hmac

from flask import request, abort

from constants.response_status_codes import ResponseStatusCodes
from constants.env import Env

class HeaderKeys:
    AUTHORIZATION = 'Authorization'

def require_api_key(func):
    @wraps(func)
    def decorated(*args, **kwargs):
        token = request.headers.get(HeaderKeys.AUTHORIZATION, '').removeprefix('Bearer ')
        # Fail closed: an empty API_SECRET rejects every request instead of
        # authenticating empty tokens. Comparison is constant-time, encoded
        # to bytes because compare_digest raises on non-ASCII str input.
        if not Env.API_SECRET.strip() or not hmac.compare_digest(
            token.encode('utf-8'),
            Env.API_SECRET.encode('utf-8')
        ):
            abort(ResponseStatusCodes.UNAUTHORIZED)
        return func(*args, **kwargs)
    return decorated
