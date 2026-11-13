from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from apps.common.views import LANG_PARAMETER

from .models import News
from .serializers import NewsDetailSerializer, NewsListSerializer

_lang = extend_schema(parameters=[LANG_PARAMETER])


@extend_schema_view(list=_lang, retrieve=_lang)
@extend_schema(tags=["Yangiliklar"])
class NewsViewSet(viewsets.ReadOnlyModelViewSet):
    """Chop etilgan maqolalar (asosiy maqola birinchi). Detal: `/api/news/<slug>/`."""

    lookup_field = "slug"
    filterset_fields = ["is_featured"]

    def get_queryset(self):
        qs = News.objects.published()
        if self.action == "retrieve":
            qs = qs.prefetch_related("images")
        return qs

    def get_serializer_class(self):
        return NewsDetailSerializer if self.action == "retrieve" else NewsListSerializer
