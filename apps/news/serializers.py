from rest_framework import serializers

from apps.common.serializers import TranslatedModelSerializer, translated

from .models import News, NewsImage


class NewsImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsImage
        fields = ["id", "image", "order"]


class NewsListSerializer(TranslatedModelSerializer):
    class Meta:
        model = News
        translated_fields = ("category", "title", "excerpt", "image_alt")
        fields = [
            "id",
            "slug",
            "image",
            "is_featured",
            "published_at",
            *translated("category", "title", "excerpt", "image_alt"),
        ]


class NewsDetailSerializer(NewsListSerializer):
    images = NewsImageSerializer(many=True, read_only=True)

    class Meta(NewsListSerializer.Meta):
        translated_fields = (*NewsListSerializer.Meta.translated_fields, "body")
        fields = [*NewsListSerializer.Meta.fields, *translated("body"), "images"]
