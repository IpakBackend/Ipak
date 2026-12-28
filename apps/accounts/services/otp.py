import string
from secrets import choice as secrets_choice
from secrets import token_urlsafe

from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import EmailMessage
from django_redis import get_redis_connection
from redis.client import Redis
from rest_framework.exceptions import Throttled, ValidationError

OTP_TTL = 120
OTP_MAX_ATTEMPTS = 5


class OTPService:
    redis: Redis = get_redis_connection(alias="default")

    @classmethod
    def generate_otp(cls, email: str) -> str:
        otp_code: str = ''.join(
            secrets_choice(seq=string.digits) for _ in range(6)
        )
        otp_hash: str = make_password(password=otp_code)
        key: str = f"otp:{email}"

        created: bool = cls.redis.set(  # type:ignore
            name=key, value=otp_hash, ex=OTP_TTL, nx=True
        )

        if not created:
            ttl: int = cls.redis.ttl(name=key)  # type:ignore

            raise Throttled(
                wait=ttl,
                detail="You already have an existing OTP code. Please wait before generating a new one.",
                code="otp_rate_limited"
            )

        return otp_code

    @classmethod
    def delete_otp(cls, email: str) -> None:
        cls.redis.delete(f"otp:{email}")

    @staticmethod
    def send_otp_code(email: str, otp_code: str) -> None:
        subject: str = "OTP code"
        message:  str = "Your OTP code is: " + str(otp_code)

        email_message = EmailMessage(
            subject=subject,
            body=message,
            to=[email]

        )
        email_message.content_subtype = "html"
        email_message.send(fail_silently=False)

    @classmethod
    def check_otp(cls, email: str, otp_code: str) -> None:
        attempt_key = f"otp_attempts:{email.strip().casefold()}"

        attempts = int(cls.redis.incr(attempt_key))  # type:ignore
        if attempts == 1:
            cls.redis.expire(attempt_key, OTP_TTL)

        if attempts > OTP_MAX_ATTEMPTS:
            ttl = int(cls.redis.ttl(attempt_key))  # type:ignore
            raise Throttled(
                wait=max(ttl, 1),
                detail="Too many OTP attempts. Please request a new code later.",
                code="otp_attempts_exceeded",
            )

        stored_hash: str = cls.redis.get(f"otp:{email}")  # type:ignore

        if not stored_hash or \
                not check_password(otp_code, stored_hash.decode()):  # type:ignore
            raise ValidationError(
                detail={"otp_code": ["Invalid OTP code"]}, code="invalid")

        cls.redis.delete(attempt_key)

    @classmethod
    def generate_reset_token(cls, email: str) -> str:
        rate_limit_key: str = f"reset_token_rate_limit:{email.lower()}"

        allowed: bool = cls.redis.set(  # type:ignore
            name=rate_limit_key,
            value="1",
            ex=OTP_TTL,
            nx=True,
        )

        if not allowed:
            ttl: int = cls.redis.ttl(name=rate_limit_key)  # type:ignore

            raise Throttled(
                wait=max(ttl, 0),
                detail="You already have an existing reset token. Please wait before generating a new one.",
                code="reset_rate_limited"
            )

        token: str = token_urlsafe(32)

        key: str = f"reset_token:{token}"

        cls.redis.set(  # type:ignore
            name=key,
            value=email,
            ex=OTP_TTL,
        )

        return token

    @classmethod
    def consume_reset_token(cls, token: str) -> bytes | None:
        return cls.redis.getdel(name=f"reset_token:{token}")  # type:ignore

    @classmethod
    def get_email_by_reset_token(cls, token: str) -> bytes | None:
        return cls.redis.get(name=f"reset_token:{token}")  # type:ignore
