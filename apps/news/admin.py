from django.contrib import admin
from django.utils import timezone
from unfold.admin import ModelAdmin, TabularInline
from unfold.contrib.forms.widgets import WysiwygWidget
from unfold.decorators import display

from apps.common.admin import image_preview, language_fieldsets

from .models import News, NewsImage


class NewsImageInline(TabularInline):
    model = NewsImage
    extra = 0
    fields = ("preview", "image", "order")
    readonly_fields = ("preview",)
    tab = True

    @display(description="Ko'rinish")
    def preview(self, obj):
        return image_preview(obj.image)


@admin.register(News)
class NewsAdmin(ModelAdmin):
    list_display = (
        "thumbnail",
        "title_uz",
        "category_uz",
        "published_at",
        "state",
        "is_featured",
        "is_active",
    )
    list_display_links = ("thumbnail", "title_uz")
    list_editable = ("is_featured", "is_active")
    list_filter = ("is_active", "is_featured", "published_at")
    search_fields = ("title_uz", "title_ru", "title_en", "body_uz")
    date_hierarchy = "published_at"
    prepopulated_fields = {"slug": ("title_en",)}
    readonly_fields = ("large_preview", "created_at", "updated_at")
    inlines = [NewsImageInline]
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "slug",
                    "published_at",
                    "is_featured",
                    "is_active",
                    "image",
                    "large_preview",
                    "created_at",
                    "updated_at",
                ],
            },
        ),
        *language_fieldsets("category", "title", "excerpt", "body", "image_alt"),
    ]

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name.startswith("body_"):
            kwargs["widget"] = WysiwygWidget
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    @display(description="Rasm")
    def thumbnail(self, obj):
        return image_preview(obj.image)

    @display(description="Ko'rinish")
    def large_preview(self, obj):
        return image_preview(obj.image, 260)

    @display(
        description="Holati",
        label={"Chop etilgan": "success", "Rejada": "info", "Yashirin": "warning"},
    )
    def state(self, obj):
        if not obj.is_active:
            return "Yashirin"
        return "Rejada" if obj.published_at > timezone.now() else "Chop etilgan"
