from __future__ import annotations

from django.conf import settings
from rest_framework import serializers


def request_language(request) -> str | None:
    """The ``?lang=`` query parameter, if it names a supported content language."""
    if request is None:
        return None
    lang = (request.query_params.get("lang") or "").lower()
    return lang if lang in settings.CONTENT_LANGUAGES else None


class TranslatedModelSerializer(serializers.ModelSerializer):
    """Returns ``name_uz/name_ru/name_en`` as-is, or a single ``name`` with ``?lang=``.

    Subclasses list the base names of their translated columns in
    ``Meta.translated_fields`` and include every ``<name>_<lang>`` column in
    ``Meta.fields``. An empty translation falls back to the default language,
    so a half-translated item never renders blank.
    """

    def to_representation(self, instance):
        data = super().to_representation(instance)
        lang = self.context.get("lang") or request_language(self.context.get("request"))
        if not lang:
            return data
        default = settings.DEFAULT_CONTENT_LANGUAGE
        for name in getattr(self.Meta, "translated_fields", ()):
            values = {code: data.pop(f"{name}_{code}", "") for code in settings.CONTENT_LANGUAGES}
            data[name] = values.get(lang) or values.get(default) or ""
        return data


def translated(*names: str) -> list[str]:
    """``translated("name")`` → ``["name_uz", "name_ru", "name_en"]``."""
    return [f"{n}_{code}" for n in names for code in settings.CONTENT_LANGUAGES]
