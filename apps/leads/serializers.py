from __future__ import annotations

import re

from rest_framework import serializers

from apps.catalog.models import Finish, Product

from .models import Lead

PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")


class LeadCreateSerializer(serializers.ModelSerializer):
    """Public contact form. Product and finish are passed by slug (`a2`, `matte`)."""

    product = serializers.SlugRelatedField(
        slug_field="slug", queryset=Product.objects.active(), required=False, allow_null=True
    )
    finish = serializers.SlugRelatedField(
        slug_field="slug", queryset=Finish.objects.active(), required=False, allow_null=True
    )
    # Honeypot: real visitors never see this field; bots fill every input.
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Lead
        fields = [
            "id",
            "type",
            "name",
            "phone",
            "email",
            "company",
            "product",
            "finish",
            "area_m2",
            "message",
            "language",
            "page_url",
            "website",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_phone(self, value: str) -> str:
        value = value.strip()
        if not PHONE_RE.match(value) or len(re.sub(r"\D", "", value)) < 7:
            raise serializers.ValidationError("Telefon raqami noto'g'ri formatda.")
        return value

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Ism kamida 2 ta belgidan iborat bo'lsin.")
        return value

    def validate_area_m2(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError("Maydon musbat son bo'lishi kerak.")
        return value

    def validate_website(self, value: str) -> str:
        if value:
            raise serializers.ValidationError("Spam aniqlandi.")
        return value

    def create(self, validated_data):
        validated_data.pop("website", None)
        return super().create(validated_data)
