from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from tasks import services
from tasks.api.serializers import TaskSerializer, TaskUpdateSerializer
from tasks.models import Task


class TaskCollectionView(ListCreateAPIView):
    serializer_class = TaskSerializer

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)

    def perform_create(self, serializer: TaskSerializer) -> None:
        serializer.instance = services.create_task(
            owner=self.request.user, **serializer.validated_data
        )


class TaskDetailView(APIView):
    def put(self, request: Request, pk: int) -> Response:
        task = get_object_or_404(Task, pk=pk, owner=request.user)
        serializer = TaskUpdateSerializer(task, data=request.data)
        serializer.is_valid(raise_exception=True)
        task = services.update_task(owner=request.user, task_id=pk, **serializer.validated_data)
        return Response(TaskSerializer(task).data)

    def delete(self, request: Request, pk: int) -> Response:
        services.delete_task(owner=request.user, task_id=pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
