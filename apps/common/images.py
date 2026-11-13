"""Shrink admin uploads before they hit the disk.

A designer's PNG swatch is often 0.5–1 MB; the site only needs a ~1400px WebP.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_WIDTH = 1400


def optimize_image(field, max_width: int = MAX_WIDTH, quality: int = 82) -> None:
    """Re-encode a freshly uploaded image as WebP, at most ``max_width`` wide.

    Only touches files that are not yet saved (new uploads), so it runs once per
    upload. Small WebP files and anything Pillow cannot read are left as-is.
    """
    if not field or getattr(field, "_committed", True):
        return
    try:
        field.seek(0)
        img = Image.open(field)
        img.load()
    except (UnidentifiedImageError, OSError, ValueError):
        field.seek(0)
        return
    if img.format == "WEBP" and img.width <= max_width:
        field.seek(0)
        return

    img = ImageOps.exif_transpose(img)
    if img.width > max_width:
        img = img.resize((max_width, round(img.height * max_width / img.width)), Image.LANCZOS)
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA" if "A" in img.getbands() else "RGB")

    buf = BytesIO()
    img.save(buf, "WEBP", quality=quality, method=6)
    name = f"{Path(field.name).stem}.webp"
    field.save(name, ContentFile(buf.getvalue()), save=False)
