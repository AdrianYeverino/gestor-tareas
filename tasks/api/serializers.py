from rest_framework import serializers

from tasks.models import Task


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["id", "title", "email", "description", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class TaskUpdateSerializer(serializers.ModelSerializer):
    """Accepts the title, the description or both."""

    email = serializers.EmailField(
        required=False, help_text="Optional. If sent, it must match the current email."
    )

    class Meta:
        model = Task
        fields = ["title", "description", "email"]
        extra_kwargs = {"title": {"required": False}}

    def validate_email(self, value: str) -> str:
        if value != self.instance.email:
            raise serializers.ValidationError("The email of a task cannot be changed.")
        return value

    def validate(self, attrs: dict) -> dict:
        attrs.pop("email", None)
        if not attrs:
            raise serializers.ValidationError("Send a title, a description or both.")
        return attrs
