from django.urls import path

from tasks.api.views import TaskCollectionView, TaskDetailView

urlpatterns = [
    path("tasks", TaskCollectionView.as_view(), name="api-task-list"),
    path("tasks/<int:pk>", TaskDetailView.as_view(), name="api-task-detail"),
]
