import math

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags

from core.images import optimise
from core.richtext import RichTextField
from core.uploads import UploadTo, image_validators, pdf_validators
from firm.models import PracticeArea, Sector, TeamMember

WORDS_PER_MINUTE = 220


class Tag(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class InsightQuerySet(models.QuerySet):
    def published(self):
        """Live on the website: published, and the publish date has passed.

        A published insight with a future date is "scheduled" and appears
        automatically at that time; no background job is needed.
        """
        return self.filter(status=Insight.Status.PUBLISHED, published_at__lte=timezone.now())

    def scheduled(self):
        return self.filter(status=Insight.Status.PUBLISHED, published_at__gt=timezone.now())


class Insight(models.Model):
    class Type(models.TextChoices):
        ARTICLE = "article", "Article"
        ALERT = "alert", "Legal alert"
        PUBLICATION = "publication", "Publication"
        CASE_NOTE = "case_note", "Case note"
        NEWS = "news", "Firm news"
        EVENT = "event", "Event"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        IN_REVIEW = "in_review", "In review"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    # Content
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    type = models.CharField(max_length=20, choices=Type.choices, default=Type.ARTICLE)
    excerpt = models.TextField(max_length=500, help_text="Summary for cards, listings and social sharing.")
    body = RichTextField(blank=True)
    key_takeaways = models.TextField(blank=True, help_text="One takeaway per line. Shown as a box above the article.")
    hero_image = models.ImageField(upload_to=UploadTo("insights"), blank=True, validators=image_validators)
    hero_image_alt = models.CharField(
        "hero image description", max_length=200, blank=True, help_text="Describe the image for screen readers."
    )
    image_credit = models.CharField(max_length=200, blank=True)
    attachment = models.FileField(
        upload_to=UploadTo("publications"),
        blank=True,
        validators=pdf_validators,
        help_text="Optional PDF (e.g. the full publication) offered as a download.",
    )

    # Classification
    authors = models.ManyToManyField(TeamMember, blank=True, related_name="insights")
    practice_areas = models.ManyToManyField(PracticeArea, blank=True, related_name="insights")
    sectors = models.ManyToManyField(Sector, blank=True, related_name="insights")
    tags = models.ManyToManyField(Tag, blank=True, related_name="insights")

    # Publishing
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    published_at = models.DateTimeField(
        "publish date",
        null=True,
        blank=True,
        help_text="Set a future date to schedule. Left empty, it is set when the insight is published.",
    )
    is_featured = models.BooleanField("featured", default=False, help_text="Highlight on the home and Insights pages.")
    reading_time = models.PositiveSmallIntegerField(default=1, editable=False, help_text="Minutes, calculated.")

    # SEO
    seo_title = models.CharField("SEO title", max_length=70, blank=True)
    seo_description = models.CharField("SEO description", max_length=160, blank=True)
    og_image = models.ImageField(
        "social sharing image",
        upload_to=UploadTo("insights/og"),
        blank=True,
        validators=image_validators,
        help_text="1200×630 px. Defaults to the hero image.",
    )

    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = InsightQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-created_at"]
        indexes = [models.Index(fields=["status", "published_at"])]
        permissions = [("publish_insight", "Can publish, schedule and archive insights")]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        optimise(self.hero_image, 2400, thumbnail=True)
        optimise(self.og_image, 1200)
        words = len(strip_tags(self.body or "").split())
        self.reading_time = max(1, math.ceil(words / WORDS_PER_MINUTE))
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            kwargs["update_fields"] = {*update_fields, "reading_time", "published_at"}
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("insights:detail", kwargs={"slug": self.slug})

    @property
    def takeaways(self):
        return [line.strip(" -•\t") for line in self.key_takeaways.splitlines() if line.strip(" -•\t")]

    @property
    def is_live(self):
        return (
            self.status == self.Status.PUBLISHED
            and self.published_at is not None
            and self.published_at <= timezone.now()
        )

    @property
    def is_scheduled(self):
        return (
            self.status == self.Status.PUBLISHED
            and self.published_at is not None
            and self.published_at > timezone.now()
        )

    @property
    def display_status(self):
        return "Scheduled" if self.is_scheduled else self.get_status_display()
