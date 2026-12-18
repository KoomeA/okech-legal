from django.db import models
from django.templatetags.static import static
from django.urls import reverse

from core.icons import ICON_CHOICES
from core.images import optimise
from core.richtext import RichTextField
from core.uploads import UploadTo, image_validators

# Portraits in static/img/team/<slug>.webp, used until a photo is uploaded.
BUNDLED_PORTRAITS = {"okech-kennedy"}


class OrderedQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class SeoFields(models.Model):
    seo_title = models.CharField(
        "SEO title", max_length=70, blank=True, help_text="Shown in search results. Defaults to the name."
    )
    seo_description = models.CharField(
        "SEO description", max_length=160, blank=True, help_text="Shown in search results. Defaults to the summary."
    )

    class Meta:
        abstract = True


class PracticeArea(SeoFields):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    icon = models.CharField(max_length=40, choices=ICON_CHOICES, default="scale")
    summary = models.TextField(max_length=400, help_text="One or two sentences for cards and listings.")
    body = RichTextField(blank=True, help_text="Full description for the practice area page.")
    hero_image = models.ImageField(upload_to=UploadTo("practice-areas"), blank=True, validators=image_validators)
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers appear first.")
    is_active = models.BooleanField("Show on website", default=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrderedQuerySet.as_manager()

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        optimise(self.hero_image, 2400, thumbnail=True)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("firm:practice_area", kwargs={"slug": self.slug})


class Service(models.Model):
    practice_area = models.ForeignKey(PracticeArea, on_delete=models.CASCADE, related_name="services")
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    @property
    def points(self):
        """The description as a list: one point per line."""
        return [line.strip(" -•\t") for line in self.description.splitlines() if line.strip(" -•\t")]


class Sector(SeoFields):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    icon = models.CharField(max_length=40, choices=ICON_CHOICES, default="building-2")
    summary = models.TextField(max_length=400)
    body = RichTextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField("Show on website", default=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrderedQuerySet.as_manager()

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("firm:sector", kwargs={"slug": self.slug})


class TeamMember(SeoFields):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    role = models.CharField(max_length=120, help_text="e.g. Managing Partner, Associate.")
    credentials = models.CharField(
        max_length=200, blank=True, help_text="e.g. LLB (Hons), Dip. Law (KSL), Advocate of the High Court of Kenya."
    )
    photo = models.ImageField(
        upload_to=UploadTo("team"),
        blank=True,
        validators=image_validators,
        help_text="Portrait, at least 800×1000 px.",
    )
    summary = models.TextField(max_length=400, blank=True, help_text="Short introduction for the team page.")
    bio = RichTextField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    linkedin_url = models.URLField("LinkedIn URL", blank=True)
    practice_areas = models.ManyToManyField(PracticeArea, blank=True, related_name="team_members")
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField("Show on website", default=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrderedQuerySet.as_manager()

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "team member"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        optimise(self.photo, 1200)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("firm:team_member", kwargs={"slug": self.slug})

    @property
    def portrait_url(self):
        """Uploaded photo, else a portrait shipped with the site (from the previous website)."""
        if self.photo:
            return self.photo.url
        if self.slug in BUNDLED_PORTRAITS:
            return static(f"img/team/{self.slug}.webp")
        return ""

    @property
    def initials(self):
        return "".join(part[0] for part in self.name.split()[:2]).upper()
