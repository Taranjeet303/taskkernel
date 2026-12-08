import re
from urllib.parse import urlsplit


REDACTED = "[REDACTED]"

SENSITIVE_KEYS = {
    "password",
    "passwd",
    "pwd",
    "secret",
    "clientsecret",
    "token",
    "accesstoken",
    "refreshtoken",
    "secrettoken",
    "apikey",
    "authorization",
    "credentials",
    "connectionstring",
    "databaseurl",
    "privatekey",
    "cookie",
    "setcookie",
}

URL_PATTERN = re.compile(
    r"\b[a-zA-Z][a-zA-Z0-9+.-]*://[^\s<>\"']+"
)

BEARER_PATTERN = re.compile(
    r"\bBearer\s+[^\s,;\"']+",
    re.IGNORECASE,
)

CREDENTIAL_PATTERN = re.compile(
    r"""(?ix)
    \b(
        password|passwd|pwd|secret[_-]?token|
        client[_-]?secret|secret|
        api[_-]?key|access[_-]?token|
        refresh[_-]?token|token|
        database[_-]?url|connection[_-]?string|
        authorization
    )\b
    ["']?\s*[:=]\s*
    (?:\[REDACTED\]|"[^"]*"|'[^']*'|[^\s,;&}\]]+)
    """
)


def sanitize_url(value):
    if value is None:
        return None

    if not isinstance(value, str):
        return REDACTED

    try:
        parsed = urlsplit(value)

        if parsed.scheme not in {"http", "https"}:
            return REDACTED

        if not parsed.hostname:
            return REDACTED

        hostname = parsed.hostname

        if ":" in hostname:
            hostname = f"[{hostname}]"

        return f"{parsed.scheme}://{hostname}"

    except ValueError:
        return REDACTED


def sanitize_text(value: str) -> str:
    value = URL_PATTERN.sub(
        lambda match: sanitize_url(match.group()),
        value,
    )

    value = BEARER_PATTERN.sub(
        f"Bearer {REDACTED}",
        value,
    )

    value = CREDENTIAL_PATTERN.sub(
        lambda match: f"{match.group(1)}={REDACTED}",
        value,
    )

    return value


def sanitize_data(value, depth: int = 0):
    if depth > 20:
        return REDACTED

    if isinstance(value, dict):
        sanitized = {}

        for key, item in value.items():
            normalized_key = re.sub(
                r"[^a-z0-9]",
                "",
                str(key).lower(),
            )

            safe_key = sanitize_text(str(key))

            if normalized_key in SENSITIVE_KEYS:
                sanitized[safe_key] = REDACTED
            else:
                sanitized[safe_key] = sanitize_data(
                    item,
                    depth + 1,
                )

        return sanitized

    if isinstance(value, (list, tuple)):
        return [
            sanitize_data(item, depth + 1)
            for item in value
        ]

    if isinstance(value, str):
        return sanitize_text(value)

    if value is None or isinstance(
        value, (int, float, bool)
    ):
        return value

    return REDACTED