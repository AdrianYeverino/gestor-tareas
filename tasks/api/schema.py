"""How the API describes itself in /api/docs."""

from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.utils import OpenApiResponse
from rest_framework import serializers


class ApiKeyScheme(OpenApiAuthenticationExtension):
    target_class = "tasks.api.authentication.ApiKeyAuthentication"
    name = "ApiKey"

    def get_security_definition(self, auto_schema) -> dict:
        return {
            "type": "apiKey",
            "in": "header",
            "name": "Authorization",
            "description": "Create a key in the page /keys and write: Token <your key>",
        }


class ErrorSerializer(serializers.Serializer):
    detail = serializers.CharField()


class UnauthorizedSerializer(ErrorSerializer):
    help = serializers.CharField()


BAD_REQUEST = {
    400: OpenApiResponse(
        {"type": "object", "additionalProperties": {"type": "array", "items": {"type": "string"}}},
        description="Invalid data. Each key is a field and each value lists its errors.",
    )
}
NOT_FOUND = {404: OpenApiResponse(ErrorSerializer, description="You have no such task.")}
COMMON = {
    401: OpenApiResponse(UnauthorizedSerializer, description="Missing or invalid API key."),
    429: OpenApiResponse(ErrorSerializer, description="Limit reached. See Retry-After."),
}
