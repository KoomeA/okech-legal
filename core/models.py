from urllib.parse import urlencode

from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from solo.models import SingletonModel

from .richtext import RichTextField
from .uploads import UploadTo, pdf_validators, private_storage


class SiteSettings(SingletonModel):
    """Firm-wide details editable from the dashboard (one row only)."""

    firm_name = models.CharField(max_length=120, default="Okech K & Co Advocates")
    tagline = models.CharField(max_length=200, default="Excellence • Strategy • Integrity")

    address = models.TextField(
        default=(
            "Pamstech House, 5th Floor\n"
            "Along Woodvale Groove, Westlands\n"
            "P.O. Box 2196-00606, Sarit Centre\n"
            "Nairobi, Kenya"
        ),
    )
    map_embed_url = models.URLField(
        max_length=1000,
        blank=True,
        help_text="Google Maps embed URL for the office (Share → Embed a map → copy the src).",
    )

    primary_phone = models.CharField(max_length=40, default="+254 722 225 225")
    secondary_phone = models.CharField(max_length=40, blank=True, default="+254 722 666 333")
    whatsapp_number = models.CharField(
        max_length=20,
        default="254722225225",
        help_text="International format, digits only (used for the WhatsApp button).",
    )
    primary_email = models.EmailField(default="litigation@okechk.co.ke")
    secondary_email = models.EmailField(blank=True)

    office_hours = models.TextField(
        default="Monday – Friday: 8:00 AM – 5:00 PM\nSaturday: By appointment only",
    )
    linkedin_url = models.URLField(blank=True)
    x_url = models.URLField("X (Twitter) URL", blank=True)

    hero_title = models.CharField(
        "home page headline",
        max_length=160,
        default="Redefining Legal Partnership in a Complex World",
    )
    hero_subtitle = models.TextField(
        "home page introduction",
        max_length=400,
        default=(
            "We bridge the gap between rigid legal theory and dynamic business needs by providing "
            "accessible, high-quality, and strategic legal representation."
        ),
    )
    highlights = models.TextField(
        "home page highlights",
        blank=True,
        default=(
            "15+ | Years of practice\n"
            "4 | Specialised departments\n"
            "7 | Industry sectors served\n"
            "All | Levels of the Kenyan courts"
        ),
        help_text="One per line: figure | label. Shown as a strip under the home page headline.",
    )
    about_heading = models.CharField(
        "who we are: heading", max_length=160, default="Strategic business solutions, not just legal opinions"
    )
    about_body = RichTextField("who we are: text", blank=True, simple=True)
    founder = models.ForeignKey(
        "firm.TeamMember",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Shown with the message on the home page.",
    )
    founder_quote = models.CharField(
        max_length=200, blank=True, default="We do not just handle files; we engineer solutions."
    )
    founder_message = RichTextField("founder's message", blank=True, simple=True)
    firm_profile = models.FileField(
        "firm profile (PDF)",
        upload_to=UploadTo("profile"),
        storage=private_storage,
        blank=True,
        validators=pdf_validators,
        help_text="Kept private. Visitors receive a time-limited link after filling in the download form.",
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site settings"

    def __str__(self):
        return "Site settings"

    @property
    def whatsapp_url(self):
        return f"https://wa.me/{self.whatsapp_number}"

    @property
    def highlight_items(self):
        items = []
        for line in self.highlights.splitlines():
            value, sep, label = line.partition("|")
            if sep and value.strip() and label.strip():
                items.append({"value": value.strip(), "label": label.strip()})
        return items

    @property
    def address_line(self):
        return ", ".join(line.strip() for line in self.address.splitlines() if line.strip())

    @property
    def map_url(self):
        """The configured embed, or a search embed for the office address."""
        if self.map_embed_url:
            return self.map_embed_url
        query = urlencode({"q": self.address_line, "output": "embed"})
        return f"https://www.google.com/maps?{query}"

    @property
    def directions_url(self):
        query = urlencode({"api": 1, "destination": self.address_line})
        return f"https://www.google.com/maps/dir/?{query}"


def validate_path(value):
    if not value.startswith("/") or "://" in value or value.startswith("//"):
        raise ValidationError("Enter a path on this site that starts with /, e.g. /news-insights")


class Redirect(models.Model):
    """Send visitors from an old address to a new one (e.g. links to the previous website)."""

    old_path = models.CharField(
        max_length=300, unique=True, validators=[validate_path], help_text="e.g. /news-insights"
    )
    new_path = models.CharField(max_length=300, validators=[validate_path], help_text="e.g. /insights/")
    is_permanent = models.BooleanField("permanent (301)", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["old_path"]

    def __str__(self):
        return f"{self.old_path} → {self.new_path}"


class Page(models.Model):
    """A simple content page: privacy notice, terms, disclaimer, careers."""

    title = models.CharField(max_length=160)
    slug = models.SlugField(
        max_length=80, unique=True, help_text="Address of the page, e.g. privacy → okechk.co.ke/privacy/"
    )
    intro = models.TextField(blank=True, max_length=400)
    body = RichTextField()
    show_in_footer = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)
    seo_description = models.CharField("SEO description", max_length=160, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("pages:page", kwargs={"slug": self.slug})
