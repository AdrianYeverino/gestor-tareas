"""Registration and the "Mis llaves" page."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from knox.models import AuthToken

from tasks import limits


@require_http_methods(["GET", "POST"])
def register(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect("task-list")

    form = UserCreationForm(request.POST or None)
    status = 200
    if request.method == "POST" and form.is_valid():
        # Only valid attempts count: a typing mistake should not use up the limit.
        if limits.allow_registration(request.META["REMOTE_ADDR"]):
            login(request, form.save())
            return redirect("task-list")
        form.add_error(None, "Se crearon muchas cuentas desde tu red. Intenta en una hora.")
        status = 429
    return render(request, "registration/register.html", {"form": form}, status=status)


@login_required
@require_GET
def key_list(request: HttpRequest) -> HttpResponse:
    return _render_keys(request)


@login_required
@never_cache
@require_POST
def key_create(request: HttpRequest) -> HttpResponse:
    # Rendered here instead of redirecting: the key is never stored, not even in the session.
    _, key = AuthToken.objects.create(request.user)
    return _render_keys(request, new_key=key)


@login_required
@require_POST
def key_delete(request: HttpRequest, digest: str) -> HttpResponse:
    deleted, _ = AuthToken.objects.filter(user=request.user, digest=digest).delete()
    if not deleted:
        raise Http404
    messages.success(request, "Llave cancelada. Ya no sirve para entrar a la API.")
    return redirect("key-list")


def _render_keys(request: HttpRequest, new_key: str | None = None) -> HttpResponse:
    keys = AuthToken.objects.filter(user=request.user, expiry__gt=timezone.now())
    context = {"keys": keys.order_by("-created"), "new_key": new_key}
    return render(request, "keys/list.html", context)
