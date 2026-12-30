from django.contrib import admin
from django.urls import include, path

from tasks.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("tasks.api.urls")),
    path("health", health, name="health"),
]
