"""Contact requests from the site's CTA (quote, sample, technical question).

The frontend currently opens `mailto:` links; `POST /api/leads/` replaces them
with a stored request the sales team works through in the admin.
"""

from __future__ import annotations

from django.db import models

from apps.common.models import BaseModel


class Lead(BaseModel):
    class Type(models.TextChoices):
        GENERAL = "general", "Bog'lanish"
        QUOTE = "quote", "Narx so'rash"
        SAMPLE = "sample", "Namuna so'rash"
        TECHNICAL = "technical", "Texnik savol"

    class Status(models.TextChoices):
        NEW = "new", "Yangi"
        IN_PROGRESS = "in_progress", "Ishlanmoqda"
        DONE = "done", "Yakunlangan"
        REJECTED = "rejected", "Rad etilgan"

    type = models.CharField("Turi", max_length=20, choices=Type.choices, default=Type.GENERAL)
    name = models.CharField("Ism", max_length=120)
    phone = models.CharField("Telefon", max_length=30)
    email = models.EmailField("Email", blank=True)
    company = models.CharField("Kompaniya", max_length=160, blank=True)
    product = models.ForeignKey(
        "catalog.Product",
        verbose_name="Mahsulot",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    finish = models.ForeignKey(
        "catalog.Finish",
        verbose_name="Rang / tekstura",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    area_m2 = models.DecimalField(
        "Taxminiy maydon (m²)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    message = models.TextField("Xabar", blank=True)

    language = models.CharField("Sayt tili", max_length=5, blank=True)
    page_url = models.URLField("Sahifa", max_length=500, blank=True)
    ip_address = models.GenericIPAddressField("IP manzil", null=True, blank=True)
    user_agent = models.CharField("Brauzer", max_length=300, blank=True)

    status = models.CharField(
        "Holati", max_length=20, choices=Status.choices, default=Status.NEW, db_index=True
    )
    manager_note = models.TextField("Menejer izohi", blank=True)

    class Meta:
        verbose_name = "Ariza"
        verbose_name_plural = "Arizalar"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.get_type_display()} — {self.name} ({self.phone})"
