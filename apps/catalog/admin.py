from django.contrib import admin
from django.db.models import Count
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.filters.admin import RelatedDropdownFilter
from unfold.decorators import display

from apps.common.admin import image_preview, language_fieldsets

from .models import (
    Certificate,
    Finish,
    FinishVariant,
    Product,
    TechnicalDocument,
    TechnicalSection,
)

# The list marks a certificate this long before its term ends, so it can be renewed.
EXPIRY_WARNING_DAYS = 60


class ImagePreviewMixin:
    @display(description="Rasm")
    def thumbnail(self, obj):
        return image_preview(getattr(obj, "image", None) or getattr(obj, "icon", None))

    @display(description="Ko'rinish")
    def large_preview(self, obj):
        return image_preview(getattr(obj, "image", None) or getattr(obj, "icon", None), 220)


@admin.register(Product)
class ProductAdmin(ImagePreviewMixin, ModelAdmin):
    list_display = ("thumbnail", "name_uz", "slug", "type_uz", "accent", "order", "is_active")
    list_display_links = ("thumbnail", "name_uz")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name_uz", "name_ru", "name_en", "slug")
    prepopulated_fields = {"slug": ("name_en",)}
    readonly_fields = ("large_preview", "created_at", "updated_at")
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "slug",
                    "accent",
                    "order",
                    "is_active",
                    "image",
                    "large_preview",
                    "created_at",
                    "updated_at",
                ],
            },
        ),
        *language_fieldsets("name", "type", "description", "spec", "image_alt", "body"),
    ]


class FinishVariantInline(ImagePreviewMixin, TabularInline):
    model = FinishVariant
    extra = 0
    tab = True
    verbose_name_plural = "Ranglar"
    fields = (
        "thumbnail",
        "code",
        "name_uz",
        "name_ru",
        "name_en",
        "ral",
        "kind",
        "image",
        "is_featured",
        "order",
        "is_active",
    )
    readonly_fields = ("thumbnail",)
    ordering = ("order", "created_at")
    show_change_link = True


@admin.register(Finish)
class FinishAdmin(ImagePreviewMixin, ModelAdmin):
    list_display = (
        "thumbnail",
        "name_uz",
        "name_ru",
        "slug",
        "variant_count",
        "order",
        "is_active",
    )
    list_display_links = ("thumbnail", "name_uz")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name_uz", "name_ru", "name_en", "slug")
    prepopulated_fields = {"slug": ("name_en",)}
    readonly_fields = ("large_preview",)
    inlines = [FinishVariantInline]
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "slug",
                    "order",
                    "is_active",
                    "image",
                    "large_preview",
                ],
            },
        ),
        *language_fieldsets("name"),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_variant_count=Count("variants"))

    @display(description="Ranglar soni", ordering="_variant_count")
    def variant_count(self, obj):
        return obj._variant_count


@admin.register(FinishVariant)
class FinishVariantAdmin(ImagePreviewMixin, ModelAdmin):
    list_display = (
        "thumbnail",
        "code",
        "name_uz",
        "name_ru",
        "finish",
        "ral",
        "kind",
        "is_featured",
        "order",
        "is_active",
    )
    list_display_links = ("thumbnail", "code", "name_uz")
    list_editable = ("order", "is_active")
    list_filter = (("finish", RelatedDropdownFilter), "is_featured", "is_active")
    list_filter_submit = True
    search_fields = ("code", "ral", "kind", "name_uz", "name_ru", "name_en", "slug")
    autocomplete_fields = ("finish",)
    prepopulated_fields = {"slug": ("code", "name_en")}
    readonly_fields = ("large_preview", "created_at", "updated_at")
    ordering = ("finish__order", "order", "created_at")
    list_select_related = ("finish",)
    list_per_page = 50
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "finish",
                    "code",
                    "ral",
                    "kind",
                    "slug",
                    "image",
                    "large_preview",
                    "is_featured",
                    "order",
                    "is_active",
                    "created_at",
                    "updated_at",
                ],
            },
        ),
        *language_fieldsets("name"),
    ]


class TechnicalDocumentInline(TabularInline):
    model = TechnicalDocument
    extra = 0
    fields = (
        "title_uz",
        "title_ru",
        "title_en",
        "file",
        "language",
        "product",
        "order",
        "is_active",
    )
    tab = True


@admin.register(TechnicalSection)
class TechnicalSectionAdmin(ImagePreviewMixin, ModelAdmin):
    list_display = ("thumbnail", "title_uz", "slug", "documents_count", "order", "is_active")
    list_display_links = ("thumbnail", "title_uz")
    list_editable = ("order", "is_active")
    search_fields = ("title_uz", "title_ru", "title_en", "slug")
    prepopulated_fields = {"slug": ("title_en",)}
    readonly_fields = ("large_preview",)
    inlines = [TechnicalDocumentInline]
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "slug",
                    "order",
                    "is_active",
                    "icon",
                    "large_preview",
                ],
            },
        ),
        *language_fieldsets("title"),
    ]

    @display(description="Hujjatlar")
    def documents_count(self, obj):
        return obj.documents.count()


@admin.register(TechnicalDocument)
class TechnicalDocumentAdmin(ModelAdmin):
    list_display = ("title_uz", "section", "product", "language", "file", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("section", "product", "language", "is_active")
    search_fields = ("title_uz", "title_ru", "title_en")
    autocomplete_fields = ("section", "product")
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "section",
                    "product",
                    "file",
                    "language",
                    "order",
                    "is_active",
                ],
            },
        ),
        *language_fieldsets("title"),
    ]


@admin.register(Certificate)
class CertificateAdmin(ImagePreviewMixin, ModelAdmin):
    list_display = (
        "thumbnail",
        "title_uz",
        "kind",
        "valid_until",
        "validity",
        "is_fire",
        "order",
        "is_active",
    )
    list_display_links = ("thumbnail", "title_uz")
    list_editable = ("order", "is_active")
    list_filter = ("kind", "is_fire", "is_active")
    search_fields = ("title_uz", "title_ru", "title_en", "issuer_uz", "slug")
    prepopulated_fields = {"slug": ("title_en",)}
    readonly_fields = ("large_preview", "created_at", "updated_at")
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "slug",
                    "kind",
                    "valid_until",
                    "is_fire",
                    "order",
                    "is_active",
                    "image",
                    "large_preview",
                    "file",
                    "pages",
                    "created_at",
                    "updated_at",
                ],
            },
        ),
        *language_fieldsets("title", "issuer"),
    ]

    @display(
        description="Holati",
        label={"Amalda": "success", "Tugayapti": "warning", "Muddati o'tgan": "danger"},
    )
    def validity(self, obj):
        days = obj.days_left
        if days is None:
            return "Muddatsiz"
        if days < 0:
            return "Muddati o'tgan"
        return "Tugayapti" if days <= EXPIRY_WARNING_DAYS else "Amalda"
