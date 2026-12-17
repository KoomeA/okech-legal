"""Upload paths, storages and validators shared by the content models.

Files get random names so uploads never collide or leak original filenames,
and live under a per-type prefix: e.g. insights/2026/12/3f2a….webp.
"""

import os
import uuid

from django.core.exceptions import ValidationError
from django.core.files.storage import storages
from django.core.validators import FileExtensionValidator
from django.utils import timezone
from django.utils.deconstruct import deconstructible

IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp", "avif"]
MAX_IMAGE_MB = 8
MAX_DOCUMENT_MB = 25


@deconstructible
class UploadTo:
    def __init__(self, prefix):
        self.prefix = prefix

    def __call__(self, instance, filename):
        ext = os.path.splitext(filename)[1].lower()[:10]
        now = timezone.now()
        return f"{self.prefix}/{now:%Y/%m}/{uuid.uuid4().hex}{ext}"

    def __eq__(self, other):
        return isinstance(other, UploadTo) and other.prefix == self.prefix


@deconstructible
class MaxFileSize:
    def __init__(self, megabytes):
        self.megabytes = megabytes

    def __call__(self, file):
        if file.size > self.megabytes * 1024 * 1024:
            raise ValidationError(f"The file is too large. The maximum size is {self.megabytes} MB.")

    def __eq__(self, other):
        return isinstance(other, MaxFileSize) and other.megabytes == self.megabytes


image_validators = [FileExtensionValidator(IMAGE_EXTENSIONS), MaxFileSize(MAX_IMAGE_MB)]
pdf_validators = [FileExtensionValidator(["pdf"]), MaxFileSize(MAX_DOCUMENT_MB)]


def private_storage():
    """Storage for gated files (presigned URLs on R2, media-private/ locally)."""
    return storages["private"]
