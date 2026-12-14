from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display

from apps.common.admin import image_preview, language_fieldsets

from .models import Project, ProjectImage, ProjectShot


class ProjectImageInline(TabularInline):
    model = ProjectImage
    extra = 0
    fields = ("preview", "image", "order")
    readonly_fields = ("preview",)
    tab = True

    @display(description="Ko'rinish")
    def preview(self, obj):
        return image_preview(obj.image)


class ProjectShotInline(TabularInline):
    model = ProjectShot
    extra = 0
    fields = ("preview", "image", "is_wide", "order", "is_active")
    readonly_fields = ("preview",)
    tab = True
    verbose_name_plural = "Obyektlardan lavhalar"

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
    inlines = [ProjectImageInline, ProjectShotInline]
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
        *language_fieldsets("title", "finish", "description", "image_alt"),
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


@admin.register(ProjectShot)
class ProjectShotAdmin(ModelAdmin):
    """Foto devor bitta ro'yxatda — tartibni butun devor bo'yicha shu yerda o'zgartirish qulay."""

    list_display = ("thumbnail", "project", "is_wide", "order", "is_active")
    list_display_links = ("thumbnail",)
    list_editable = ("is_wide", "order", "is_active")
    list_filter = ("is_active", "is_wide", "project")
    list_select_related = ("project",)
    autocomplete_fields = ("project",)
    readonly_fields = ("large_preview", "created_at", "updated_at")
    fields = (
        "project",
        "image",
        "large_preview",
        "is_wide",
        "order",
        "is_active",
        "created_at",
        "updated_at",
    )

    @display(description="Rasm")
    def thumbnail(self, obj):
        return image_preview(obj.image)

    @display(description="Ko'rinish")
    def large_preview(self, obj):
        return image_preview(obj.image, 260)
