from __future__ import annotations

from django.db import models

from apps.common.images import optimize_image
from apps.common.models import ActiveQuerySet, BaseModel, OrderedModel, UploadTo

# The site shows project photos up to 1600px wide (gallery 01, photo wall).
PHOTO_MAX_WIDTH = 1600


class Project(OrderedModel):
    slug = models.SlugField("Slug", max_length=120, unique=True)
    title_uz = models.CharField("Nomi (uz)", max_length=200)
    title_ru = models.CharField("Nomi (ru)", max_length=200, blank=True)
    title_en = models.CharField("Nomi (en)", max_length=200, blank=True)
    description_uz = models.TextField("Tavsif (uz)", blank=True)
    description_ru = models.TextField("Tavsif (ru)", blank=True)
    description_en = models.TextField("Tavsif (en)", blank=True)
    finish_uz = models.CharField(
        "Panellar (uz)",
        max_length=255,
        blank=True,
        help_text="Saytda «Panellar: …» qatori — qanday rang/tekstura ishlatilgan.",
    )
    finish_ru = models.CharField("Panellar (ru)", max_length=255, blank=True)
    finish_en = models.CharField("Panellar (en)", max_length=255, blank=True)
    image = models.ImageField(
        "Asosiy rasm",
        upload_to=UploadTo("projects"),
        blank=True,
        help_text="Galereyada 01 — binoning umumiy ko'rinishi, 1600×1000.",
    )
    image_alt_uz = models.CharField("Rasm alt matni (uz)", max_length=255, blank=True)
    image_alt_ru = models.CharField("Rasm alt matni (ru)", max_length=255, blank=True)
    image_alt_en = models.CharField("Rasm alt matni (en)", max_length=255, blank=True)
    location = models.CharField("Joylashuv", max_length=160, blank=True)
    year = models.PositiveIntegerField("Yil", null=True, blank=True)
    products = models.ManyToManyField(
        "catalog.Product",
        verbose_name="Ishlatilgan mahsulotlar",
        blank=True,
        related_name="projects",
    )
    is_featured = models.BooleanField("Tanlangan", default=False)
    is_concept = models.BooleanField(
        "Konseptual vizual",
        default=False,
        help_text="Haqiqiy foto emas — saytda «Konseptual vizual» yorlig'i chiqadi",
    )

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Loyiha"
        verbose_name_plural = "Loyihalar"

    def __str__(self) -> str:
        return self.title_uz

    def save(self, *args, **kwargs):
        optimize_image(self.image, max_width=PHOTO_MAX_WIDTH)
        super().save(*args, **kwargs)


class ProjectImage(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(
        "Rasm",
        upload_to=UploadTo("projects/gallery"),
        help_text="Galereyada 02–03 — fasad va ACP teksturasi yaqindan, 800×490.",
    )
    order = models.PositiveIntegerField("Tartib", default=0)

    class Meta:
        verbose_name = "Loyiha rasmi"
        verbose_name_plural = "Galereya"
        ordering = ("order", "created_at")

    def __str__(self) -> str:
        return f"{self.project} — {self.order}"

    def save(self, *args, **kwargs):
        optimize_image(self.image, max_width=PHOTO_MAX_WIDTH)
        super().save(*args, **kwargs)


class ProjectShot(OrderedModel):
    """«Obyektlardan lavhalar» — loyihalar sahifasidagi foto devor."""

    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name="shots", verbose_name="Loyiha"
    )
    image = models.ImageField(
        "Rasm",
        upload_to=UploadTo("projects/shots"),
        help_text="Tik foto 1600×2400; keng (gorizontal) foto 2400×1600.",
    )
    is_wide = models.BooleanField(
        "Keng",
        default=False,
        help_text=(
            "Gorizontal foto, to'rda ikki ustun egallaydi. Qatorlar to'la chiqishi uchun "
            "keng foto juft katakdan boshlansin va 3–4 ustunli to'rda oxirgi ustunga tushmasin."
        ),
    )

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Obyekt lavhasi"
        verbose_name_plural = "Obyektlardan lavhalar"

    def __str__(self) -> str:
        return f"{self.project} — {self.order}"

    def save(self, *args, **kwargs):
        optimize_image(self.image, max_width=PHOTO_MAX_WIDTH)
        super().save(*args, **kwargs)
