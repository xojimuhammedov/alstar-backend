"""Admin helpers shared by every content app."""

from __future__ import annotations

from django.conf import settings
from django.utils.html import format_html

LANGUAGE_TABS = {"uz": "O'zbekcha", "ru": "Русский", "en": "English"}


def language_fieldsets(*names: str, extra: dict[str, tuple[str, ...]] | None = None):
    """One unfold tab per content language holding that language's columns.

    ``language_fieldsets("name", "desc")`` → tabs "O'zbekcha" (name_uz, desc_uz), …
    """
    extra = extra or {}
    return [
        (
            LANGUAGE_TABS[code],
            {
                "classes": ["tab"],
                "fields": [f"{n}_{code}" for n in names] + list(extra.get(code, ())),
            },
        )
        for code in settings.CONTENT_LANGUAGES
    ]


def image_preview(image, size: int = 56):
    """Thumbnail for list_display / readonly fields."""
    if not image:
        return "—"
    return format_html(
        '<img src="{}" alt="" style="width:{}px;height:{}px;object-fit:cover;border-radius:6px">',
        image.url,
        size,
        size,
    )
