from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from tasks.api.views import TaskCollectionView, TaskDetailView

# The documentation is open: people read it before they have a key.
PUBLIC = {"authentication_classes": [], "permission_classes": [], "throttle_classes": []}

urlpatterns = [
    path("tasks", TaskCollectionView.as_view(), name="api-task-list"),
    path("tasks/<int:pk>", TaskDetailView.as_view(), name="api-task-detail"),
    path("schema", SpectacularAPIView.as_view(**PUBLIC), name="api-schema"),
    path(
        "docs",
        SpectacularSwaggerView.as_view(url_name="api-schema", **PUBLIC),
        name="api-docs",
    ),
]
