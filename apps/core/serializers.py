from rest_framework import serializers

from apps.common.serializers import TranslatedModelSerializer, translated

from .models import Faq, SiteSettings


class SiteSettingsSerializer(TranslatedModelSerializer):
    phones = serializers.ListField(child=serializers.CharField(), read_only=True)
    same_as = serializers.ListField(
        source="social_links", child=serializers.URLField(), read_only=True
    )
    geo = serializers.SerializerMethodField()
    stats = serializers.SerializerMethodField()

    class Meta:
        model = SiteSettings
        translated_fields = ("address",)
        fields = [
            "company_name",
            "legal_name",
            "tagline",
            "email",
            "phones",
            "founding_year",
            *translated("address"),
            "city",
            "region",
            "postal_code",
            "country",
            "geo_region",
            "geo",
            "stats",
            "instagram",
            "telegram",
            "facebook",
            "linkedin",
            "youtube",
            "same_as",
            "hero_video_url",
        ]

    def get_geo(self, obj) -> dict | None:
        if obj.latitude is None or obj.longitude is None:
            return None
        return {"lat": float(obj.latitude), "lng": float(obj.longitude)}

    def get_stats(self, obj) -> dict:
        # Same shape as `site.stats` in alstar-web: null = hidden on the site.
        return {
            "years": obj.stats_years,
            "facility_m2": obj.stats_facility_m2,
            "projects": obj.stats_projects,
            "team": obj.stats_team,
        }


class FaqSerializer(TranslatedModelSerializer):
    class Meta:
        model = Faq
        translated_fields = ("question", "answer")
        fields = ["id", "order", *translated("question", "answer")]
