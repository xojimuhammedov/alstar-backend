from rest_framework import serializers

from apps.common.serializers import TranslatedModelSerializer, translated

from .models import Project, ProjectImage


class ProjectImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectImage
        fields = ["id", "image", "order"]


class ProjectListSerializer(TranslatedModelSerializer):
    class Meta:
        model = Project
        translated_fields = ("title", "image_alt")
        fields = [
            "id",
            "slug",
            "order",
            "image",
            "location",
            "year",
            "is_featured",
            "is_concept",
            *translated("title", "image_alt"),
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
