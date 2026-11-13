from __future__ import annotations

from django.db.models import Prefetch
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.models import Product, TechnicalDocument, TechnicalSection
from apps.catalog.serializers import (
    FinishSerializer,
    ProductListSerializer,
    TechnicalSectionSerializer,
)
from apps.catalog.views import finishes_with_variants
from apps.common.views import LANG_PARAMETER
from apps.news.models import News
from apps.news.serializers import NewsListSerializer
from apps.projects.models import Project
from apps.projects.serializers import ProjectListSerializer

from .models import Faq, SiteSettings
from .serializers import FaqSerializer, SiteSettingsSerializer


@extend_schema(tags=["Sayt"], parameters=[LANG_PARAMETER], responses=SiteSettingsSerializer)
class SiteSettingsView(APIView):
    """Kompaniya ma'lumotlari: telefon, email, manzil, statistika, ijtimoiy tarmoqlar."""

    def get(self, request):
        return Response(
            SiteSettingsSerializer(SiteSettings.load(), context={"request": request}).data
        )


@extend_schema_view(
    list=extend_schema(parameters=[LANG_PARAMETER]),
    retrieve=extend_schema(parameters=[LANG_PARAMETER]),
)
@extend_schema(tags=["Sayt"])
class FaqViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Faq.objects.active()
    serializer_class = FaqSerializer
    pagination_class = None


@extend_schema(tags=["Sayt"], parameters=[LANG_PARAMETER], responses=OpenApiTypes.OBJECT)
class HomeView(APIView):
    """Bosh sahifa uchun barcha kontent bitta so'rovda (SSG build vaqtida qulay).

    Qaytaradi: `site`, `products`, `finishes`, `projects`, `news` (asosiy + 3 ta oxirgi),
    `technical`, `faq`.
    """

    def get(self, request):
        ctx = {"request": request}
        news = News.objects.published()
        sections = TechnicalSection.objects.active().prefetch_related(
            Prefetch(
                "documents",
                queryset=TechnicalDocument.objects.active().select_related("section", "product"),
                to_attr="active_documents",
            )
        )
        return Response(
            {
                "site": SiteSettingsSerializer(SiteSettings.load(), context=ctx).data,
                "products": ProductListSerializer(
                    Product.objects.active(), many=True, context=ctx
                ).data,
                "finishes": FinishSerializer(finishes_with_variants(), many=True, context=ctx).data,
                "projects": ProjectListSerializer(
                    Project.objects.active(), many=True, context=ctx
                ).data,
                "news": NewsListSerializer(news[:4], many=True, context=ctx).data,
                "technical": TechnicalSectionSerializer(sections, many=True, context=ctx).data,
                "faq": FaqSerializer(Faq.objects.active(), many=True, context=ctx).data,
            }
        )


@extend_schema(tags=["Tizim"], responses=OpenApiTypes.OBJECT)
class HealthView(APIView):
    def get(self, request):
        from django.conf import settings

        return Response({"status": "ok", "env": settings.APP_ENV})
