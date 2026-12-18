"""Optimise images as they are uploaded.

New uploads are resized (never enlarged), stripped of metadata such as GPS
location, and stored as WebP. Images shown on cards also get a smaller copy
next to them, `<name>.w800.webp`, used through the `thumb_url` template filter.
"""

import logging
import os
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

logger = logging.getLogger(__name__)

QUALITY = 82
THUMB_WIDTH = 800


def thumb_name(name):
    return f"{os.path.splitext(name)[0]}.w{THUMB_WIDTH}.webp"


def _webp(image, max_width):
    if image.width > max_width:
        image = image.copy()
        image.thumbnail((max_width, max_width * 10), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    image.save(buffer, "WEBP", quality=QUALITY, method=5)
    return ContentFile(buffer.getvalue())


def _open(field_file):
    field_file.seek(0)
    image = ImageOps.exif_transpose(Image.open(field_file))
    if image.mode not in ("RGB", "RGBA"):
        has_alpha = image.mode in ("LA", "PA") or (image.mode == "P" and "transparency" in image.info)
        image = image.convert("RGBA" if has_alpha else "RGB")
    return image


def optimise(field_file, max_width, *, thumbnail=False):
    """Re-encode a newly assigned image before the model is saved.

    Does nothing for files already stored (so editing other fields never
    re-processes an image) or for files Pillow cannot read (the field's
    validators report those).
    """
    if not field_file or getattr(field_file, "_committed", True):
        return
    try:
        image = _open(field_file)
    except (UnidentifiedImageError, OSError):
        logger.warning("Could not read uploaded image %s; stored as uploaded", field_file.name)
        return
    original_name = os.path.basename(field_file.name)
    field_file.save(f"{os.path.splitext(original_name)[0]}.webp", _webp(image, max_width), save=False)
    if thumbnail:
        field_file.storage.save(thumb_name(field_file.name), _webp(image, THUMB_WIDTH))


def make_thumbnail(field_file):
    """Create the card-size copy for an image already in storage (management command)."""
    name = thumb_name(field_file.name)
    with field_file.open("rb"):
        image = _open(field_file)
    if field_file.storage.exists(name):
        field_file.storage.delete(name)
    field_file.storage.save(name, _webp(image, THUMB_WIDTH))
