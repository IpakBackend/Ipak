from django.contrib.auth.backends import BaseBackend
from django.http import HttpRequest
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import Token

from .models import Account
from .services import AuthService


class AccountAuthenticationBackend(BaseBackend):
    def authenticate(
            self,
            request: HttpRequest,
            username: str | None = None,
            password: str | None = None,
            **kwargs
    ) -> Account | None:
        try:
            account: Account = Account.objects.get(username=username)
            if password is not None and account.check_password(raw_password=password):
                return account
        except Account.DoesNotExist:
            return None

        return None

    def get_user(self, user_id: int) -> Account | None:
        try:
            return Account.objects.get(id=user_id)
        except Account.DoesNotExist:
            return None


class AccountJWTAuthenticationBackend(JWTAuthentication):
    def authenticate(self, request: Request) -> tuple[Account, Token] | None:
        header: bytes | None = self.get_header(request=request)
        if header is None:
            return None

        raw_token: bytes | None = self.get_raw_token(header=header)
        if raw_token is None:
            return None

        validated_token: Token = self.get_validated_token(raw_token=raw_token)

        return self._authenticate_credentials(validated_token=validated_token)

    def _authenticate_credentials(
            self,
            validated_token: Token,
    ) -> tuple[Account, Token]:
        account: Account = self.get_user(validated_token=validated_token)

        sid: str | None = validated_token.payload.get("sid")
        if not sid:
            raise AuthenticationFailed("Missing or invalid session id")

        if not AuthService.is_valid(sid=sid):
            raise AuthenticationFailed("Session revoked")

        return account, validated_token
