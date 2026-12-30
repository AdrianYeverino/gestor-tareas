from django.urls import reverse
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    Throttled,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

from tasks.limits import EmailLimitReached
from tasks.models import Task

KEY_HELP = "Create an API key at {url} and send it in the header 'Authorization: Token <your key>'."


def api_exception_handler(exc: Exception, context: dict) -> Response | None:
    if isinstance(exc, Task.DoesNotExist):
        exc = NotFound()
    elif isinstance(exc, EmailLimitReached):
        exc = Throttled(exc.wait, "You have reached your email limit for today.")
    response = exception_handler(exc, context)
    if isinstance(exc, NotAuthenticated | AuthenticationFailed):
        url = context["request"].build_absolute_uri(reverse("key-list"))
        response.data["help"] = KEY_HELP.format(url=url)
    return response
