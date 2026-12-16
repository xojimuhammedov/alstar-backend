"""Products (PE / B1 / A2), finishes (colours) and the Technical Center."""

from __future__ import annotations

from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from apps.common.images import optimize_image
from apps.common.models import ActiveQuerySet, NamedUploadTo, OrderedModel, UploadTo


class Product(OrderedModel):
    class Accent(models.TextChoices):
        # Matches the dot colour classes used by the Products section.
        DEFAULT = "", "Standart (kulrang)"
        YELLOW = "yellow", "Sariq"
        RED = "red", "Qizil"

    slug = models.SlugField(
        "Slug", max_length=80, unique=True, help_text="URL uchun: pe, b1, a2 → /products/a2/"
    )
    name_uz = models.CharField("Nomi (uz)", max_length=120)
    name_ru = models.CharField("Nomi (ru)", max_length=120, blank=True)
    name_en = models.CharField("Nomi (en)", max_length=120, blank=True)
    type_uz = models.CharField("O'zak turi (uz)", max_length=120, blank=True)
    type_ru = models.CharField("O'zak turi (ru)", max_length=120, blank=True)
    type_en = models.CharField("O'zak turi (en)", max_length=120, blank=True)
    description_uz = models.TextField("Qisqa tavsif (uz)", blank=True)
    description_ru = models.TextField("Qisqa tavsif (ru)", blank=True)
    description_en = models.TextField("Qisqa tavsif (en)", blank=True)
    spec_uz = models.CharField("Xususiyat yorlig'i (uz)", max_length=160, blank=True)
    spec_ru = models.CharField("Xususiyat yorlig'i (ru)", max_length=160, blank=True)
    spec_en = models.CharField("Xususiyat yorlig'i (en)", max_length=160, blank=True)
    body_uz = models.TextField("To'liq matn (uz)", blank=True, help_text="Mahsulot sahifasi uchun")
    body_ru = models.TextField("To'liq matn (ru)", blank=True)
    body_en = models.TextField("To'liq matn (en)", blank=True)
    image = models.ImageField("Rasm", upload_to=UploadTo("products"), blank=True)
    image_alt_uz = models.CharField("Rasm alt matni (uz)", max_length=255, blank=True)
    image_alt_ru = models.CharField("Rasm alt matni (ru)", max_length=255, blank=True)
    image_alt_en = models.CharField("Rasm alt matni (en)", max_length=255, blank=True)
    accent = models.CharField(
        "Belgi rangi", max_length=10, choices=Accent.choices, default=Accent.DEFAULT, blank=True
    )

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"

    def __str__(self) -> str:
        return self.name_uz

    def save(self, *args, **kwargs):
        optimize_image(self.image)
        super().save(*args, **kwargs)


class Finish(OrderedModel):
    """Katalog bo'limi (Mat, Yaltiroq, Metallik, Ko'zgu · Sparkling · Brush, …).

    Saytdagi /ranglar/ sahifasida filtr tugmasi va bo'lim sarlavhasi; tartibi bosma
    katalog sahifalari bo'yicha.
    """

    slug = models.SlugField("Slug", max_length=80, unique=True)
    name_uz = models.CharField("Nomi (uz)", max_length=120)
    name_ru = models.CharField("Nomi (ru)", max_length=120, blank=True)
    name_en = models.CharField("Nomi (en)", max_length=120, blank=True)
    image = models.ImageField(
        "Muqova rasmi",
        upload_to=UploadTo("finishes"),
        blank=True,
        help_text="Kartadagi panel teksturasi. PNG/JPG avtomatik WebP ga o'giriladi.",
    )

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Katalog bo'limi"
        verbose_name_plural = "Katalog bo'limlari"

    def __str__(self) -> str:
        return self.name_uz

    def save(self, *args, **kwargs):
        optimize_image(self.image)
        super().save(*args, **kwargs)


class FinishVariant(OrderedModel):
    """Bitta rang (ALS-028 Antratsit kulrang …), tekstura turi ichida."""

    finish = models.ForeignKey(
        Finish, on_delete=models.CASCADE, related_name="variants", verbose_name="Tekstura turi"
    )
    code = models.CharField(
        "Kod", max_length=20, db_index=True, help_text="Katalogdagi kod, masalan ALS-028."
    )
    slug = models.SlugField(
        "Slug",
        max_length=120,
        unique=True,
        blank=True,
        help_text="Bo'sh qoldirilsa kod va nomdan yasaladi.",
    )
    name_uz = models.CharField("Nomi (uz)", max_length=120)
    name_ru = models.CharField("Nomi (ru)", max_length=120, blank=True)
    name_en = models.CharField("Nomi (en)", max_length=120, blank=True)
    ral = models.CharField("RAL", max_length=20, blank=True, help_text="Masalan RAL 7016.")
    kind = models.CharField(
        "Turi",
        max_length=40,
        blank=True,
        help_text="RAL bo'lmagan ranglar uchun pastki tur: Mirror, Sparkling, Brush.",
    )
    image = models.ImageField(
        "Rasm",
        upload_to=UploadTo("finishes/variants"),
        help_text="Rang namunasi. PNG/JPG avtomatik WebP ga o'giriladi.",
    )
    is_featured = models.BooleanField(
        "Kartada ko'rsatish",
        default=False,
        help_text="Tekstura kartasida shu rang nomi chiqadi (masalan «Antratsit kulrang»).",
    )

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Rang"
        verbose_name_plural = "Ranglar"

    def __str__(self) -> str:
        return f"{self.code} {self.name_uz}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        optimize_image(self.image)
        super().save(*args, **kwargs)

    def _unique_slug(self) -> str:
        base = slugify(f"{self.code}-{self.name_en or self.name_uz}")[:110] or "rang"
        slug, n = base, 2
        while FinishVariant.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug, n = f"{base}-{n}", n + 1
        return slug


class TechnicalSection(OrderedModel):
    """A card in the Technical Center (datasheets, certificates, …)."""

    slug = models.SlugField("Slug", max_length=80, unique=True)
    title_uz = models.CharField("Sarlavha (uz)", max_length=160)
    title_ru = models.CharField("Sarlavha (ru)", max_length=160, blank=True)
    title_en = models.CharField("Sarlavha (en)", max_length=160, blank=True)
    icon = models.ImageField("Ikonka", upload_to=UploadTo("technical/icons"), blank=True)

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Texnik bo'lim"
        verbose_name_plural = "Texnik markaz bo'limlari"

    def __str__(self) -> str:
        return self.title_uz


def stored_size(file) -> int | None:
    """Size in bytes, or None when there is no file (or it is missing on disk)."""
    try:
        return file.size if file else None
    except OSError:
        return None


DOCUMENT_EXTENSIONS = ["pdf", "doc", "docx", "xls", "xlsx", "zip", "dwg", "jpg", "png"]


class TechnicalDocument(OrderedModel):
    section = models.ForeignKey(
        TechnicalSection,
        verbose_name="Bo'lim",
        on_delete=models.CASCADE,
        related_name="documents",
    )
    product = models.ForeignKey(
        Product,
        verbose_name="Mahsulot",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documents",
        help_text="Ixtiyoriy: hujjat qaysi mahsulotga tegishli",
    )
    title_uz = models.CharField("Sarlavha (uz)", max_length=200)
    title_ru = models.CharField("Sarlavha (ru)", max_length=200, blank=True)
    title_en = models.CharField("Sarlavha (en)", max_length=200, blank=True)
    file = models.FileField(
        "Fayl",
        max_length=200,
        upload_to=NamedUploadTo("technical/files"),
        validators=[FileExtensionValidator(DOCUMENT_EXTENSIONS)],
    )
    language = models.CharField(
        "Hujjat tili",
        max_length=5,
        choices=[("", "Barcha tillar"), ("uz", "O'zbekcha"), ("ru", "Русский"), ("en", "English")],
        blank=True,
    )

    objects = ActiveQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Texnik hujjat"
        verbose_name_plural = "Texnik hujjatlar"

    def __str__(self) -> str:
        return self.title_uz

    @property
    def file_size(self) -> int | None:
        return stored_size(self.file)


class CertificateQuerySet(ActiveQuerySet):
    def current(self):
        """Active and not expired — what the site may show (ALSTAR: no expired documents)."""
        today = timezone.localdate()
        return self.active().filter(Q(valid_until__isnull=True) | Q(valid_until__gte=today))


class Certificate(OrderedModel):
    """A slide of the certificate carousel, also listed in the Technical Center."""

    class Kind(models.TextChoices):
        CERTIFICATE = "certificate", "Sertifikat"
        DOCUMENT = "document", "Hujjat"
        PATENT = "patent", "Patent"

    slug = models.SlugField(
        "Slug",
        max_length=80,
        unique=True,
        help_text="Saytdagi havola: iso-9001 → #cert-iso-9001",
    )
    kind = models.CharField("Turi", max_length=20, choices=Kind.choices, default=Kind.CERTIFICATE)
    title_uz = models.CharField("Nomi (uz)", max_length=200)
    title_ru = models.CharField("Nomi (ru)", max_length=200, blank=True)
    title_en = models.CharField("Nomi (en)", max_length=200, blank=True)
    issuer_uz = models.CharField("Kim bergan, raqami (uz)", max_length=255, blank=True)
    issuer_ru = models.CharField("Kim bergan, raqami (ru)", max_length=255, blank=True)
    issuer_en = models.CharField("Kim bergan, raqami (en)", max_length=255, blank=True)
    valid_until = models.DateField(
        "Amal qilish muddati",
        null=True,
        blank=True,
        db_index=True,
        help_text="Shu kundan keyin saytda avtomatik yashiriladi. Muddatsiz bo'lsa bo'sh qoldiring",
    )
    is_fire = models.BooleanField(
        "Yong'in xavfsizligi hujjati",
        default=False,
        help_text="Texnik markazdagi «Yong'in xavfsizligi hujjatlari» bo'limida ham chiqadi.",
    )
    image = models.ImageField(
        "Rasm",
        upload_to=UploadTo("certificates"),
        help_text="Hujjatning birinchi sahifasi (JPG/PNG). WebP ga avtomatik o'giriladi.",
    )
    file = models.FileField(
        "To'liq fayl (PDF)",
        max_length=200,
        upload_to=NamedUploadTo("certificates/files"),
        validators=[FileExtensionValidator(["pdf", "jpg", "jpeg", "png"])],
        blank=True,
        help_text="«Yuklab olish» tugmasi shu faylni beradi; bo'sh bo'lsa — birinchi sahifa rasmi.",
    )
    pages = models.PositiveSmallIntegerField("Sahifalar soni", default=1)

    objects = CertificateQuerySet.as_manager()

    class Meta(OrderedModel.Meta):
        verbose_name = "Sertifikat"
        verbose_name_plural = "Sertifikatlar"

    def __str__(self) -> str:
        return self.title_uz

    def save(self, *args, **kwargs):
        optimize_image(self.image)
        super().save(*args, **kwargs)

    @property
    def days_left(self) -> int | None:
        """Days until the term ends (negative = expired); None without a term."""
        return (self.valid_until - timezone.localdate()).days if self.valid_until else None

    @property
    def file_size(self) -> int | None:
        return stored_size(self.file)
