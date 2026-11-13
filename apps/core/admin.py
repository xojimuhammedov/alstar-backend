from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse
from unfold.admin import ModelAdmin

from apps.common.admin import language_fieldsets

from .models import Faq, SiteSettings


@admin.register(SiteSettings)
class SiteSettingsAdmin(ModelAdmin):
    """Singleton: the changelist jumps straight to the one row's edit form."""

    fieldsets = [
        (
            "Kompaniya",
            {
                "classes": ["tab"],
                "fields": [
                    "company_name",
                    "legal_name",
                    "tagline",
                    "email",
                    "phone_primary",
                    "phone_secondary",
                    "founding_year",
                    "hero_video_url",
                ],
            },
        ),
        (
            "Manzil va geo",
            {
                "classes": ["tab"],
                "fields": [
                    "address_uz",
                    "address_ru",
                    "address_en",
                    "city",
                    "region",
                    "postal_code",
                    "country",
                    "geo_region",
                    "latitude",
                    "longitude",
                ],
            },
        ),
        (
            "Statistika",
            {
                "classes": ["tab"],
                "description": "Bo'sh qoldirilgan ko'rsatkich saytda ko'rinmaydi.",
                "fields": ["stats_years", "stats_facility_m2", "stats_projects", "stats_team"],
            },
        ),
        (
            "Ijtimoiy tarmoqlar",
            {
                "classes": ["tab"],
                "fields": [
                    "instagram",
                    "telegram",
                    "facebook",
                    "linkedin",
                    "youtube",
                ],
            },
        ),
    ]

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = SiteSettings.load()
        return HttpResponseRedirect(reverse("admin:core_sitesettings_change", args=[obj.pk]))


@admin.register(Faq)
class FaqAdmin(ModelAdmin):
    list_display = ("question_uz", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("question_uz", "question_ru", "question_en", "answer_uz")
    fieldsets = [
        ("Umumiy", {"classes": ["tab"], "fields": ["order", "is_active"]}),
        *language_fieldsets("question", "answer"),
    ]
