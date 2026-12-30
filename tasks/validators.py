from django.core.exceptions import ValidationError
from django.utils.translation import get_language


def validate_single_line(value: str) -> None:
    """Reject line breaks: the title goes in the subject of an email."""
    if value.splitlines() != [value]:
        in_spanish = (get_language() or "").startswith("es")
        raise ValidationError(
            "El título debe ir en una sola línea."
            if in_spanish
            else "The title must be a single line.",
            code="multiline",
        )
