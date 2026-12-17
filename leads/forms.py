from django import forms
from django.urls import reverse
from django.utils.html import format_html

from firm.models import PracticeArea

from .models import Enquiry, ProfileDownload
from .spam import SpamProtectedForm

INPUT = "field-input"


def consent_field():
    return forms.BooleanField(
        required=True, error_messages={"required": "Please confirm you have read the privacy notice."}
    )


def consent_label():
    # Built per form (not at import) so the URLconf is loaded by then.
    return format_html(
        'I agree to the firm handling my details as set out in the <a href="{}">privacy notice</a>.',
        reverse("pages:page", kwargs={"slug": "privacy"}),
    )


class StyledForm:
    """Give every visible input the site's field style."""

    def style_fields(self):
        self.fields["consent"].label = consent_label()
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, (forms.HiddenInput, forms.CheckboxInput)) or name == "website":
                continue
            widget.attrs.setdefault("class", INPUT)


class EnquiryForm(StyledForm, SpamProtectedForm, forms.ModelForm):
    consent = consent_field()

    class Meta:
        model = Enquiry
        fields = ("name", "email", "phone", "organisation", "practice_area", "subject", "message", "consent")
        labels = {  # noqa: RUF012
            "name": "Full name",
            "email": "Email address",
            "phone": "Phone number",
            "organisation": "Organisation",
            "practice_area": "Area of law",
            "subject": "Subject",
            "message": "How can we help?",
        }
        help_texts = {  # noqa: RUF012
            "message": "A brief outline is enough. Please do not include confidential details at this stage.",
        }
        widgets = {  # noqa: RUF012
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "type": "tel", "inputmode": "tel"}),
            "organisation": forms.TextInput(attrs={"autocomplete": "organization"}),
            "message": forms.Textarea(attrs={"rows": 6}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        area = self.fields["practice_area"]
        area.queryset = PracticeArea.objects.active()
        area.empty_label = "Not sure / general enquiry"
        self.fields["subject"].required = False
        self.style_fields()


class ProfileDownloadForm(StyledForm, SpamProtectedForm, forms.ModelForm):
    consent = consent_field()

    class Meta:
        model = ProfileDownload
        fields = ("name", "email", "phone", "organisation", "consent")
        labels = {  # noqa: RUF012
            "name": "Full name",
            "email": "Work email",
            "phone": "Phone number",
            "organisation": "Organisation",
        }
        widgets = {  # noqa: RUF012
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "type": "tel", "inputmode": "tel"}),
            "organisation": forms.TextInput(attrs={"autocomplete": "organization"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()
