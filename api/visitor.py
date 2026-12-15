import hashlib
import os
import re
import secrets

from fastapi import Request, Response

from flowscript.security import is_playground_mode


COOKIE_NAME = "taskkernel_visitor"
COOKIE_MAX_AGE = 7 * 24 * 60 * 60


def get_visitor_id(
    request: Request,
    response: Response,
) -> str | None:

    if not is_playground_mode():
        return None

    token = request.cookies.get(COOKIE_NAME)

    if not token or not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        token = secrets.token_urlsafe(32)

        response.set_cookie(
            key=COOKIE_NAME,
            value=token,
            httponly=True,
            secure=os.getenv("COOKIE_SECURE", "true").lower() == "true",
            samesite="strict",
            max_age=COOKIE_MAX_AGE,
            path="/",
        )

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()