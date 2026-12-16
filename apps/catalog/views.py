from django.db.models import Prefetch
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import filters, viewsets

from apps.common.views import LANG_PARAMETER

from .models import (
    Certificate,
    Finish,
    FinishVariant,
    Product,
    TechnicalDocument,
    TechnicalSection,
)
from .serializers import (
    CertificateSerializer,
    FinishSerializer,
    FinishVariantSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    TechnicalDocumentSerializer,
    TechnicalSectionSerializer,
)

_lang = extend_schema(parameters=[LANG_PARAMETER])


@extend_schema_view(list=_lang, retrieve=_lang)
@extend_schema(tags=["Mahsulotlar"])
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """Panel turlari (PE, B1, A2). Detal sahifa slug bo'yicha: `/api/products/a2/`."""

    queryset = Product.objects.active()
    lookup_field = "slug"
    pagination_class = None

    def get_serializer_class(self):
        return ProductDetailSerializer if self.action == "retrieve" else ProductListSerializer


def finishes_with_variants():
    """Faol tekstura turlari, ichidagi faol ranglar bilan (bitta qo'shimcha so'rov)."""
    return Finish.objects.active().prefetch_related(
        Prefetch("variants", queryset=FinishVariant.objects.active(), to_attr="active_variants")
    )


@extend_schema_view(list=_lang, retrieve=_lang)
@extend_schema(tags=["Ranglar va teksturalar"])
class FinishViewSet(viewsets.ReadOnlyModelViewSet):
    """Tekstura turlari (Mat, Yaltiroq, …), har birining ichida ranglar ro'yxati."""

    serializer_class = FinishSerializer
    lookup_field = "slug"
    pagination_class = None

    def get_queryset(self):
        return finishes_with_variants()


@extend_schema_view(
    list=extend_schema(
        parameters=[
            LANG_PARAMETER,
            OpenApiParameter("finish", str, description="Tekstura turi slug: `matte,glossy`"),
            OpenApiParameter("search", str, description="Kod, nom yoki RAL bo'yicha qidiruv"),
        ]
    ),
    retrieve=_lang,
)
@extend_schema(tags=["Ranglar va teksturalar"])
class FinishVariantViewSet(viewsets.ReadOnlyModelViewSet):
    """Barcha ranglar. Filtr: `?finish=matte` (vergul bilan bir nechta), `?search=7016`."""

    serializer_class = FinishVariantSerializer
    lookup_field = "slug"
    pagination_class = None
    filter_backends = [filters.SearchFilter]
    search_fields = [
        "code",
        "ral",
        "kind",
        "name_uz",
        "name_ru",
        "name_en",
        "finish__name_uz",
        "finish__name_ru",
        "finish__name_en",
    ]

    def get_queryset(self):
        qs = (
            FinishVariant.objects.active()
            .filter(finish__is_active=True)
            .select_related("finish")
            .order_by("finish__order", "order", "created_at")
        )
        if finish := self.request.query_params.get("finish"):
            qs = qs.filter(finish__slug__in=[s.strip() for s in finish.split(",") if s.strip()])
        return qs


def sections_with_documents():
    """Faol texnik bo'limlar, ichidagi faol hujjatlar bilan (bitta qo'shimcha so'rov)."""
    return TechnicalSection.objects.active().prefetch_related(
        Prefetch(
            "documents",
            queryset=TechnicalDocument.objects.active().select_related("section", "product"),
            to_attr="active_documents",
        )
    )


@extend_schema_view(list=_lang, retrieve=_lang)
@extend_schema(tags=["Texnik markaz"])
class TechnicalSectionViewSet(viewsets.ReadOnlyModelViewSet):
    """Texnik markaz bo'limlari, ichida faol hujjatlar bilan."""

    serializer_class = TechnicalSectionSerializer
    lookup_field = "slug"
    pagination_class = None

    def get_queryset(self):
        return sections_with_documents()


@extend_schema_view(list=_lang, retrieve=_lang)
@extend_schema(tags=["Texnik markaz"])
class TechnicalDocumentViewSet(viewsets.ReadOnlyModelViewSet):
    """Barcha hujjatlar. Filtrlar: `?section=certificates`, `?product=a2`, `?language=ru`."""

    serializer_class = TechnicalDocumentSerializer
    filterset_fields = ["language"]

    def get_queryset(self):
        qs = TechnicalDocument.objects.active().select_related("section", "product")
        params = self.request.query_params
        if section := params.get("section"):
            qs = qs.filter(section__slug=section)
        if product := params.get("product"):
            qs = qs.filter(product__slug=product)
        return qs


@extend_schema_view(list=_lang, retrieve=_lang)
@extend_schema(tags=["Texnik markaz"])
class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    """Sertifikat va patentlar. Muddati (`valid_until`) o'tganlari qaytmaydi."""

    serializer_class = CertificateSerializer
    lookup_field = "slug"
    pagination_class = None

    def get_queryset(self):
        return Certificate.objects.current()
