"""Company-wide data (NAP, stats, socials) and the FAQ.

``SiteSettings`` replaces ``alstar-web/src/config/site.ts``: the single source of
truth for name, address and phone that the UI, meta tags and JSON-LD all use.
"""

from __future__ import annotations

from django.db import models

from apps.common.models import ActiveQuerySet, BaseModel, OrderedModel


class SiteSettings(BaseModel):
    company_name = models.CharField("Kompaniya nomi", max_length=120, default="ALSTAR")
    legal_name = models.CharField(
        "Rasmiy nomi", max_length=200, default="ALSTAR", help_text='Masalan: "ALSTAR" MChJ'
    )
    tagline = models.CharField("Shior", max_length=200, default="Aluminium Composite Panel")
    email = models.EmailField("Email", default="info@alstar.uz")
    phone_primary = models.CharField("Asosiy telefon", max_length=30, default="+998 77 000 87 00")
    phone_secondary = models.CharField("Qo'shimcha telefon", max_length=30, blank=True)
    founding_year = models.PositiveIntegerField("Tashkil topgan yil", default=2013)

    # Address — empty fields are left out of JSON-LD / geo tags on the site.
    address_uz = models.CharField("Manzil (uz)", max_length=255, blank=True)
    address_ru = models.CharField("Manzil (ru)", max_length=255, blank=True)
    address_en = models.CharField("Manzil (en)", max_length=255, blank=True)
    city = models.CharField("Shahar", max_length=100, blank=True)
    region = models.CharField("Viloyat", max_length=100, blank=True)
    postal_code = models.CharField("Pochta indeksi", max_length=20, blank=True)
    country = models.CharField("Davlat (ISO kodi)", max_length=2, default="UZ")
    geo_region = models.CharField(
        "geo.region kodi", max_length=10, default="UZ", help_text="Masalan: UZ-TO, UZ-TK"
    )
    latitude = models.DecimalField("Kenglik", max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(
        "Uzunlik", max_digits=9, decimal_places=6, null=True, blank=True
    )

    # Key figures — `null` hides the figure everywhere on the site.
    stats_years = models.PositiveIntegerField("Yillik tajriba", null=True, blank=True, default=13)
    stats_facility_m2 = models.PositiveIntegerField(
        "Ishlab chiqarish maydoni (m²)", null=True, blank=True
    )
    stats_projects = models.PositiveIntegerField("Bajarilgan loyihalar", null=True, blank=True)
    stats_team = models.PositiveIntegerField("Jamoa a'zolari", null=True, blank=True, default=100)

    instagram = models.URLField("Instagram", blank=True)
    telegram = models.URLField("Telegram", blank=True)
    facebook = models.URLField("Facebook", blank=True)
    linkedin = models.URLField("LinkedIn", blank=True)
    youtube = models.URLField("YouTube", blank=True)
    hero_video_url = models.URLField(
        "Hero video havolasi", blank=True, help_text='"Video tanishuv" tugmasi uchun'
    )

    class Meta:
        verbose_name = "Sayt sozlamalari"
        verbose_name_plural = "Sayt sozlamalari"

    def __str__(self) -> str:
        return "Sayt sozlamalari"

    @classmethod
    def load(cls) -> SiteSettings:
        obj = cls.objects.order_by("created_at").first()
        return obj or cls.objects.create()

    @property
    def phones(self) -> list[str]:
        return [p for p in (self.phone_primary, self.phone_secondary) if p]

    @property
    def social_links(self) -> list[str]:
        return [
            u
            for u in (self.instagram, self.telegram, self.facebook, self.linkedin, self.youtube)
            if u
        ]


class Faq(OrderedModel):
    question_uz = models.CharField("Savol (uz)", max_length=300)
    question_ru = models.CharField("Savol (ru)", max_length=300, blank=True)
    question_en = models.CharField("Savol (en)", max_length=300, blank=True)
    answer_uz = models.TextField("Javob (uz)")
    answer_ru = models.TextField("Javob (ru)", blank=True)
    answer_en = models.TextField("Javob (en)", blank=True)

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Savol-javob"
        verbose_name_plural = "Savol-javoblar (FAQ)"

    def __str__(self) -> str:
        return self.question_uz
