from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display

from apps.common.admin import image_preview, language_fieldsets

from .models import Project, ProjectImage


class ProjectImageInline(TabularInline):
    model = ProjectImage
    extra = 0
    fields = ("preview", "image", "order")
    readonly_fields = ("preview",)
    tab = True

    @display(description="Ko'rinish")
    def preview(self, obj):
        return image_preview(obj.image)


@admin.register(Project)
class ProjectAdmin(ModelAdmin):
    list_display = (
        "thumbnail",
        "title_uz",
        "location",
        "year",
        "featured_badge",
        "is_concept",
        "order",
        "is_active",
    )
    list_display_links = ("thumbnail", "title_uz")
    list_editable = ("order", "is_active")
    list_filter = ("is_active", "is_featured", "is_concept", "year")
    search_fields = ("title_uz", "title_ru", "title_en", "location")
    prepopulated_fields = {"slug": ("title_en",)}
    filter_horizontal = ("products",)
    readonly_fields = ("large_preview", "created_at", "updated_at")
    inlines = [ProjectImageInline]
    fieldsets = [
        (
            "Umumiy",
            {
                "classes": ["tab"],
                "fields": [
                    "slug",
                    "location",
                    "year",
                    "products",
                    "is_featured",
                    "is_concept",
                    "order",
                    "is_active",
                    "image",
                    "large_preview",
                    "created_at",
                    "updated_at",
                ],
            },
        ),
        *language_fieldsets("title", "description", "image_alt"),
    ]

    @display(description="Rasm")
    def thumbnail(self, obj):
        return image_preview(obj.image)

    @display(description="Ko'rinish")
    def large_preview(self, obj):
        return image_preview(obj.image, 260)

    @display(description="Tanlangan", label={"Ha": "success"})
    def featured_badge(self, obj):
        return "Ha" if obj.is_featured else ""
