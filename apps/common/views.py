from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter

LANG_PARAMETER = OpenApiParameter(
    name="lang",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    enum=["uz", "ru", "en"],
    required=False,
    description=(
        "Berilsa, tarjima maydonlari bitta kalitga birlashadi (masalan `name`). "
        "Berilmasa, `name_uz`, `name_ru`, `name_en` alohida qaytadi."
    ),
)
