from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated, NotFound
from rest_framework.response import Response
from rest_framework.views import exception_handler

from tasks.models import Task

KEY_HELP = (
    "Create an API key in the web page and send it in the header 'Authorization: Token <your key>'."
)


def api_exception_handler(exc: Exception, context: dict) -> Response | None:
    if isinstance(exc, Task.DoesNotExist):
        exc = NotFound()
    response = exception_handler(exc, context)
    if isinstance(exc, NotAuthenticated | AuthenticationFailed):
        response.data["help"] = KEY_HELP
    return response
