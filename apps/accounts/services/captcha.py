import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError


class TurnstileUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Captcha verification is temporarily unavailable."
    default_code = "captcha_unavailable"


def verify_turnstile(token: str, expected_action: str) -> None:
    body = json.dumps({
        "secret": settings.TURNSTILE_SECRET_KEY,
        "response": token,
    }).encode()

    request = Request(
        "https://challenges.cloudflare.com/turnstile/v0/siteverify",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=5) as response:
            result = json.loads(response.read())
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise TurnstileUnavailable() from exc

    if not result.get("success") or result.get("action") != expected_action:
        raise ValidationError({
            "captcha_token": ["Captcha verification failed. Please try again."]
        })
