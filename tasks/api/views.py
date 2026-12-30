from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from tasks import services
from tasks.api.schema import BAD_REQUEST, COMMON, NOT_FOUND
from tasks.api.serializers import TaskSerializer, TaskUpdateSerializer
from tasks.models import Task


@extend_schema_view(
    get=extend_schema(
        operation_id="list_tasks",
        summary="List your tasks, newest first",
        responses={200: TaskSerializer(many=True)} | NOT_FOUND | COMMON,
    ),
    post=extend_schema(
        operation_id="create_task",
        summary="Create a task and email its address",
        responses={201: TaskSerializer} | BAD_REQUEST | COMMON,
    ),
)
class TaskCollectionView(ListCreateAPIView):
    serializer_class = TaskSerializer

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)

    def perform_create(self, serializer: TaskSerializer) -> None:
        serializer.instance = services.create_task(
            owner=self.request.user, **serializer.validated_data
        )


class TaskDetailView(APIView):
    @extend_schema(
        operation_id="update_task",
        summary="Change the title, the description or both",
        description="Sends an email only if something changed. The email address cannot change.",
        request=TaskUpdateSerializer,
        responses={200: TaskSerializer} | BAD_REQUEST | NOT_FOUND | COMMON,
    )
    def put(self, request: Request, pk: int) -> Response:
        task = get_object_or_404(Task, pk=pk, owner=request.user)
        serializer = TaskUpdateSerializer(task, data=request.data)
        serializer.is_valid(raise_exception=True)
        task = services.update_task(owner=request.user, task_id=pk, **serializer.validated_data)
        return Response(TaskSerializer(task).data)

    @extend_schema(
        operation_id="delete_task",
        summary="Delete a task",
        responses={204: None} | NOT_FOUND | COMMON,
    )
    def delete(self, request: Request, pk: int) -> Response:
        services.delete_task(owner=request.user, task_id=pk)
        return Response(status=status.HTTP_204_NO_CONTENT)
