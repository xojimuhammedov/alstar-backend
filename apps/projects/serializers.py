from rest_framework import serializers

from apps.common.models import localized
from apps.common.serializers import TranslatedModelSerializer, request_language, translated

from .models import Project, ProjectImage, ProjectShot


class ProjectImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectImage
        fields = ["id", "image", "order"]


class ProjectListSerializer(TranslatedModelSerializer):
    class Meta:
        model = Project
        translated_fields = ("title", "finish", "image_alt")
        fields = [
            "id",
            "slug",
            "order",
            "image",
            "location",
            "year",
            "is_featured",
            "is_concept",
            *translated("title", "finish", "image_alt"),
        ]


class ProjectDetailSerializer(ProjectListSerializer):
    images = ProjectImageSerializer(many=True, read_only=True)
    products = serializers.SlugRelatedField(slug_field="slug", many=True, read_only=True)

    class Meta(ProjectListSerializer.Meta):
        translated_fields = (*ProjectListSerializer.Meta.translated_fields, "description")
        fields = [
            *ProjectListSerializer.Meta.fields,
            *translated("description"),
            "products",
            "images",
        ]


class ProjectShotSerializer(serializers.ModelSerializer):
    """A photo-wall tile. `project_title` follows `?lang=` (uz without it)."""

    project = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    project_title = serializers.SerializerMethodField()

    class Meta:
        model = ProjectShot
        fields = ["id", "project", "project_title", "image", "is_wide", "order"]

    def get_project_title(self, obj) -> str:
        return localized(obj.project, "title", request_language(self.context.get("request")))
