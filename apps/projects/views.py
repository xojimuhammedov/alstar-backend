from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from apps.common.views import LANG_PARAMETER

from .models import Project
from .serializers import ProjectDetailSerializer, ProjectListSerializer

_lang = extend_schema(parameters=[LANG_PARAMETER])


@extend_schema_view(list=_lang, retrieve=_lang)
@extend_schema(tags=["Loyihalar"])
class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """Loyihalar. Filtr: `?is_featured=true`. Detal: `/api/projects/<slug>/`."""

    lookup_field = "slug"
    filterset_fields = ["is_featured"]

    def get_queryset(self):
        qs = Project.objects.active()
        if self.action == "retrieve":
            qs = qs.prefetch_related("images", "products")
        return qs

    def get_serializer_class(self):
        return ProjectDetailSerializer if self.action == "retrieve" else ProjectListSerializer
