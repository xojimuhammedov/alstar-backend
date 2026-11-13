from __future__ import annotations

from django.db import models

from apps.common.models import ActiveQuerySet, BaseModel, OrderedModel, UploadTo


class Project(OrderedModel):
    slug = models.SlugField("Slug", max_length=120, unique=True)
    title_uz = models.CharField("Nomi (uz)", max_length=200)
    title_ru = models.CharField("Nomi (ru)", max_length=200, blank=True)
    title_en = models.CharField("Nomi (en)", max_length=200, blank=True)
    description_uz = models.TextField("Tavsif (uz)", blank=True)
    description_ru = models.TextField("Tavsif (ru)", blank=True)
    description_en = models.TextField("Tavsif (en)", blank=True)
    image = models.ImageField("Asosiy rasm", upload_to=UploadTo("projects"), blank=True)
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


class ProjectImage(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField("Rasm", upload_to=UploadTo("projects/gallery"))
    order = models.PositiveIntegerField("Tartib", default=0)

    class Meta:
        verbose_name = "Loyiha rasmi"
        verbose_name_plural = "Galereya"
        ordering = ("order", "created_at")

    def __str__(self) -> str:
        return f"{self.project} — {self.order}"
