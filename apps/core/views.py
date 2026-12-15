from __future__ import annotations

from django.conf import settings
from django.db.models import Prefetch
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_control
from django.views.decorators.gzip import gzip_page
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
from apps.common.images import image_info
from apps.common.views import LANG_PARAMETER
from apps.news.models import News
from apps.news.serializers import NewsDetailSerializer, NewsListSerializer
from apps.projects.models import Project, ProjectShot
from apps.projects.serializers import (
    ProjectDetailSerializer,
    ProjectListSerializer,
    ProjectShotSerializer,
)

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


def with_image_info(data):
    """Adds ``image_info`` next to every ``image`` / ``icon`` URL in serialized content."""
    if isinstance(data, list):
        return [with_image_info(item) for item in data]
    if not isinstance(data, dict):
        return data
    out = {key: with_image_info(value) for key, value in data.items()}
    url = data.get("image") or data.get("icon")
    if url:
        out["image_info"] = image_info(url.split(settings.MEDIA_URL, 1)[-1])
    return out


@extend_schema(tags=["Sayt"], responses=OpenApiTypes.OBJECT)
@method_decorator([cache_control(public=True, max_age=60), gzip_page], name="dispatch")
class ContentView(APIView):
    """alstar-web uchun butun sayt kontenti bitta so'rovda, uch tilda (`title_uz`, …).

    Sayt shu ma'lumotni build paytida ham, sahifa ochilganda ham o'qiydi. Rasmlar yonida
    `image_info` (`hash`, `width`, `height`) keladi.
    """

    authentication_classes = ()

    def get(self, request):
        ctx = {"request": request}

        def many(serializer, queryset):
            return serializer(queryset, many=True, context=ctx).data

        projects = Project.objects.active().prefetch_related("images", "products")
        shots = ProjectShot.objects.active().filter(project__is_active=True)
        content = {
            "site": SiteSettingsSerializer(SiteSettings.load(), context=ctx).data,
            "products": many(ProductListSerializer, Product.objects.active()),
            "finishes": many(FinishSerializer, finishes_with_variants()),
            "projects": many(ProjectDetailSerializer, projects),
            "shots": many(ProjectShotSerializer, shots.select_related("project")),
            "news": many(NewsDetailSerializer, News.objects.published().prefetch_related("images")),
            "technical": many(TechnicalSectionSerializer, TechnicalSection.objects.active()),
            "faq": many(FaqSerializer, Faq.objects.active()),
        }
        return Response(with_image_info(content))


@extend_schema(tags=["Tizim"], responses=OpenApiTypes.OBJECT)
class HealthView(APIView):
    def get(self, request):
        return Response({"status": "ok", "env": settings.APP_ENV})
