from collections.abc import Callable

from django.http import HttpRequest, HttpResponse
from django.utils import translation


class EnglishAPIMiddleware:
    """Screens are in Spanish, but the API always answers in English."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if not request.path.startswith("/api/"):
            return self.get_response(request)
        with translation.override("en"):
            return self.get_response(request)
