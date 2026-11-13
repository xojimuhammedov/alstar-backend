from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Admin panel user. A custom model from day one keeps later changes migration-safe."""

    phone_number = models.CharField("Telefon raqami", max_length=20, blank=True)

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"
