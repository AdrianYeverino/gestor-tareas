from django import forms

from tasks.models import Task


class MultilineField(forms.CharField):
    """Browsers send CRLF; storing LF avoids seeing a change where there is none."""

    widget = forms.Textarea

    def to_python(self, value):
        return super().to_python(value).replace("\r\n", "\n")


class TaskCreateForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "email", "description"]
        field_classes = {"description": MultilineField}


class TaskUpdateForm(forms.ModelForm):
    """Leaves the email out: it cannot change once the task exists."""

    class Meta:
        model = Task
        fields = ["title", "description"]
        field_classes = {"description": MultilineField}
