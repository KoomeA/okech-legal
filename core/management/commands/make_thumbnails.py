"""Create the card-size image copies for images uploaded before they existed.

New uploads get one automatically; run this once after restoring media from a
backup or importing content another way:  python manage.py make_thumbnails
"""

from django.core.management.base import BaseCommand

from core.images import make_thumbnail
from firm.models import PracticeArea
from insights.models import Insight


class Command(BaseCommand):
    help = "Create card-size copies (*.w800.webp) of insight and practice-area images."

    def handle(self, *args, **options):
        done = failed = 0
        for model in (Insight, PracticeArea):
            for obj in model.objects.exclude(hero_image=""):
                try:
                    make_thumbnail(obj.hero_image)
                    done += 1
                except OSError as error:
                    failed += 1
                    self.stderr.write(f"{model.__name__} {obj.pk}: {error}")
        self.stdout.write(self.style.SUCCESS(f"Created {done} thumbnail(s); {failed} failed."))
