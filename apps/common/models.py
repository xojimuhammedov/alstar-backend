"""Shared model building blocks.

Mirrors the csrtravel-back schema conventions: UUID primary keys, created_at /
updated_at timestamps and flat per-language columns (``name_uz``, ``name_ru``,
``name_en``) instead of a separate translations table.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils.deconstruct import deconstructible
from django.utils.text import slugify


class BaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField("Yaratilgan", auto_now_add=True)
    updated_at = models.DateTimeField("Yangilangan", auto_now=True)

    class Meta:
        abstract = True


class OrderedModel(BaseModel):
    """Content the site shows in a fixed, admin-controlled order."""

    order = models.PositiveIntegerField("Tartib raqami", default=0, db_index=True)
    is_active = models.BooleanField(
        "Faol", default=True, help_text="O'chirilsa saytda ko'rinmaydi."
    )

    class Meta:
        abstract = True
        ordering = ("order", "created_at")


class ActiveQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


@deconstructible
class UploadTo:
    """``upload_to`` callable: ``<folder>/<uuid>.<ext>`` — no user-supplied names on disk."""

    def __init__(self, folder: str):
        self.folder = folder

    def __call__(self, instance, filename: str) -> str:
        ext = Path(filename).suffix.lower()[:10]
        return f"{self.folder}/{uuid.uuid4().hex}{ext}"

    def __eq__(self, other):
        return type(other) is type(self) and other.folder == self.folder


@deconstructible
class NamedUploadTo(UploadTo):
    """``<folder>/<uuid>/<title>.<ext>`` — visitors save the file under a readable name."""

    def __call__(self, instance, filename: str) -> str:
        ext = Path(filename).suffix.lower()[:10]
        name = slugify(getattr(instance, "title_uz", ""))[:60] or "hujjat"
        if not name.startswith("alstar"):
            name = f"alstar-{name}"
        return f"{self.folder}/{uuid.uuid4().hex}/{name}{ext}"


def localized(instance, field: str, lang: str | None = None) -> str:
    """Value of ``<field>_<lang>``, falling back to the default language."""
    lang = lang or settings.DEFAULT_CONTENT_LANGUAGE
    value = getattr(instance, f"{field}_{lang}", "") or ""
    if not value and lang != settings.DEFAULT_CONTENT_LANGUAGE:
        value = getattr(instance, f"{field}_{settings.DEFAULT_CONTENT_LANGUAGE}", "") or ""
    return value
