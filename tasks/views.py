from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import connection
from django.http import Http404, HttpRequest, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_GET
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from tasks import services
from tasks.forms import TaskCreateForm, TaskUpdateForm
from tasks.limits import EmailLimitReached
from tasks.models import Task

EMAIL_LIMIT_MESSAGE = "Llegaste al límite de avisos por correo de hoy. Intenta mañana."


@require_GET
def health(request: HttpRequest) -> JsonResponse:
    """Report that the app is up and can reach the database."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return JsonResponse({"status": "ok"})


class OwnTasksMixin(LoginRequiredMixin):
    """Limits every page to the tasks of the signed-in user; others are a 404."""

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)


class TaskListView(OwnTasksMixin, ListView):
    template_name = "tasks/list.html"
    context_object_name = "tasks"
    paginate_by = 50


class TaskCreateView(LoginRequiredMixin, CreateView):
    template_name = "tasks/form.html"
    form_class = TaskCreateForm
    extra_context = {"heading": "Nueva tarea", "submit": "Crear tarea"}

    def form_valid(self, form):
        try:
            services.create_task(owner=self.request.user, **form.cleaned_data)
        except EmailLimitReached:
            form.add_error(None, EMAIL_LIMIT_MESSAGE)
            return self.form_invalid(form)
        messages.success(self.request, "Tarea creada.")
        return redirect("task-list")


class TaskUpdateView(OwnTasksMixin, UpdateView):
    template_name = "tasks/form.html"
    form_class = TaskUpdateForm
    extra_context = {"heading": "Editar tarea", "submit": "Guardar cambios"}

    def form_valid(self, form):
        try:
            services.update_task(
                owner=self.request.user, task_id=self.kwargs["pk"], **form.cleaned_data
            )
        except Task.DoesNotExist as error:
            raise Http404 from error
        except EmailLimitReached:
            form.add_error(None, EMAIL_LIMIT_MESSAGE)
            return self.form_invalid(form)
        messages.success(self.request, "Tarea guardada.")
        return redirect("task-list")


class TaskDeleteView(OwnTasksMixin, DeleteView):
    template_name = "tasks/confirm_delete.html"

    def form_valid(self, form):
        try:
            services.delete_task(owner=self.request.user, task_id=self.kwargs["pk"])
        except Task.DoesNotExist as error:
            raise Http404 from error
        messages.success(self.request, "Tarea eliminada.")
        return redirect("task-list")
