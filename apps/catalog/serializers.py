from rest_framework import serializers

from apps.common.serializers import TranslatedModelSerializer, translated

from .models import (
    Certificate,
    Finish,
    FinishVariant,
    Product,
    TechnicalDocument,
    TechnicalSection,
)


class ProductListSerializer(TranslatedModelSerializer):
    class Meta:
        model = Product
        translated_fields = ("name", "type", "description", "spec", "image_alt")
        fields = [
            "id",
            "slug",
            "order",
            "accent",
            "image",
            *translated("name", "type", "description", "spec", "image_alt"),
        ]


class TechnicalDocumentSerializer(TranslatedModelSerializer):
    file_size = serializers.IntegerField(read_only=True, allow_null=True)
    section = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    product = serializers.SlugRelatedField(slug_field="slug", read_only=True)

    class Meta:
        model = TechnicalDocument
        translated_fields = ("title",)
        fields = [
            "id",
            "section",
            "product",
            "file",
            "file_size",
            "language",
            "order",
            *translated("title"),
        ]


class ProductDetailSerializer(ProductListSerializer):
    documents = serializers.SerializerMethodField()

    class Meta(ProductListSerializer.Meta):
        translated_fields = (*ProductListSerializer.Meta.translated_fields, "body")
        fields = [*ProductListSerializer.Meta.fields, *translated("body"), "documents"]

    def get_documents(self, obj):
        docs = obj.documents.active().select_related("section")
        return TechnicalDocumentSerializer(docs, many=True, context=self.context).data


class FinishVariantSerializer(TranslatedModelSerializer):
    finish = serializers.SlugRelatedField(slug_field="slug", read_only=True)

    class Meta:
        model = FinishVariant
        translated_fields = ("name",)
        fields = [
            "id",
            "slug",
            "finish",
            "code",
            "ral",
            "kind",
            "image",
            "order",
            *translated("name"),
        ]


class FinishSerializer(TranslatedModelSerializer):
    """Tekstura turi + ichidagi faol ranglar (`variants`).

    `featured` — kartada nomi chiqadigan rang (admin belgilagan, bo'lmasa birinchisi).
    """

    variants = serializers.SerializerMethodField()
    variants_count = serializers.SerializerMethodField()
    featured = serializers.SerializerMethodField()

    class Meta:
        model = Finish
        translated_fields = ("name",)
        fields = [
            "id",
            "slug",
            "order",
            "image",
            *translated("name"),
            "featured",
            "variants_count",
            "variants",
        ]

    def _variants(self, obj):
        # Prefetched as `active_variants` by the views.
        variants = getattr(obj, "active_variants", None)
        if variants is None:
            variants = list(obj.variants.active())
        return variants

    def get_variants(self, obj):
        return FinishVariantSerializer(self._variants(obj), many=True, context=self.context).data

    def get_variants_count(self, obj) -> int:
        return len(self._variants(obj))

    def get_featured(self, obj):
        variants = self._variants(obj)
        featured = next((v for v in variants if v.is_featured), variants[0] if variants else None)
        if featured is None:
            return None
        return FinishVariantSerializer(featured, context=self.context).data


class TechnicalSectionSerializer(TranslatedModelSerializer):
    documents = serializers.SerializerMethodField()

    class Meta:
        model = TechnicalSection
        translated_fields = ("title",)
        fields = ["id", "slug", "order", "icon", *translated("title"), "documents"]

    def get_documents(self, obj):
        # Prefetched as `active_documents` by the view.
        docs = getattr(obj, "active_documents", None)
        if docs is None:
            docs = obj.documents.active()
        return TechnicalDocumentSerializer(docs, many=True, context=self.context).data


class CertificateSerializer(TranslatedModelSerializer):
    file_size = serializers.IntegerField(read_only=True, allow_null=True)

    class Meta:
        model = Certificate
        translated_fields = ("title", "issuer")
        fields = [
            "id",
            "slug",
            "kind",
            "order",
            "image",
            "file",
            "file_size",
            "pages",
            "valid_until",
            "is_fire",
            *translated("title", "issuer"),
        ]
