from django.db import models
from solo.models import SingletonModel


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

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site settings"

    def __str__(self):
        return "Site settings"

    @property
    def whatsapp_url(self):
        return f"https://wa.me/{self.whatsapp_number}"
