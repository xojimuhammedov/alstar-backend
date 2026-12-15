from __future__ import annotations

from django.db import models
from django.utils import timezone

from apps.common.images import optimize_image
from apps.common.models import ActiveQuerySet, BaseModel, UploadTo


class NewsQuerySet(ActiveQuerySet):
    def published(self):
        return self.active().filter(published_at__lte=timezone.now())


class News(BaseModel):
    slug = models.SlugField("Slug", max_length=160, unique=True)
    category_uz = models.CharField("Rukn (uz)", max_length=120, blank=True)
    category_ru = models.CharField("Rukn (ru)", max_length=120, blank=True)
    category_en = models.CharField("Rukn (en)", max_length=120, blank=True)
    title_uz = models.CharField("Sarlavha (uz)", max_length=255)
    title_ru = models.CharField("Sarlavha (ru)", max_length=255, blank=True)
    title_en = models.CharField("Sarlavha (en)", max_length=255, blank=True)
    excerpt_uz = models.TextField("Qisqacha (uz)", blank=True)
    excerpt_ru = models.TextField("Qisqacha (ru)", blank=True)
    excerpt_en = models.TextField("Qisqacha (en)", blank=True)
    body_uz = models.TextField("Matn (uz)", blank=True)
    body_ru = models.TextField("Matn (ru)", blank=True)
    body_en = models.TextField("Matn (en)", blank=True)
    image = models.ImageField("Muqova rasmi", upload_to=UploadTo("news"), blank=True)
    image_alt_uz = models.CharField("Rasm alt matni (uz)", max_length=255, blank=True)
    image_alt_ru = models.CharField("Rasm alt matni (ru)", max_length=255, blank=True)
    image_alt_en = models.CharField("Rasm alt matni (en)", max_length=255, blank=True)
    is_featured = models.BooleanField(
        "Asosiy maqola", default=False, help_text="Bo'limda katta kartochkada chiqadi"
    )
    is_active = models.BooleanField("Faol", default=True)
    published_at = models.DateTimeField("Chop etilgan sana", default=timezone.now, db_index=True)

    objects = NewsQuerySet.as_manager()

    class Meta:
        verbose_name = "Yangilik / maqola"
        verbose_name_plural = "Yangiliklar va maqolalar"
        ordering = ("-is_featured", "-published_at")

    def __str__(self) -> str:
        return self.title_uz

    def save(self, *args, **kwargs):
        optimize_image(self.image)
        super().save(*args, **kwargs)


class NewsImage(BaseModel):
    news = models.ForeignKey(News, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField("Rasm", upload_to=UploadTo("news/gallery"))
    order = models.PositiveIntegerField("Tartib", default=0)

    class Meta:
        verbose_name = "Maqola rasmi"
        verbose_name_plural = "Galereya"
        ordering = ("order", "created_at")

    def __str__(self) -> str:
        return f"{self.news} — {self.order}"

    def save(self, *args, **kwargs):
        optimize_image(self.image)
        super().save(*args, **kwargs)
