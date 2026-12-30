from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from tasks import views

urlpatterns = [
    path("", views.TaskListView.as_view(), name="task-list"),
    path("tasks/new", views.TaskCreateView.as_view(), name="task-create"),
    path("tasks/<int:pk>/edit", views.TaskUpdateView.as_view(), name="task-update"),
    path("tasks/<int:pk>/delete", views.TaskDeleteView.as_view(), name="task-delete"),
    path("login", LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("logout", LogoutView.as_view(), name="logout"),
    path("health", views.health, name="health"),
]
