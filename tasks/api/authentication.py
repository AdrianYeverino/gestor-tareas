from knox.auth import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed


class ApiKeyAuthentication(TokenAuthentication):
    """Knox authentication that also answers 401 when the key is not readable text."""

    def authenticate_credentials(self, token: bytes):
        # Keys are hexadecimal. Other bytes would fail while decoding or in PostgreSQL.
        if not token.isalnum():
            raise AuthenticationFailed("Invalid token.")
        return super().authenticate_credentials(token)
