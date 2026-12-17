from import_export import fields, resources
from import_export.widgets import ManyToManyWidget

from firm.models import PracticeArea

from .models import Enquiry, ProfileDownload, Subscriber


class EnquiryResource(resources.ModelResource):
    practice_area = fields.Field(attribute="practice_area__name", column_name="practice_area")
    assigned_to = fields.Field(attribute="assigned_to__username", column_name="assigned_to")

    class Meta:
        model = Enquiry
        fields = (
            "id", "created_at", "status", "name", "email", "phone", "organisation", "subject",
            "message", "practice_area", "source_path", "assigned_to", "notes",
        )  # fmt: skip
        export_order = fields


class ProfileDownloadResource(resources.ModelResource):
    class Meta:
        model = ProfileDownload
        fields = ("id", "created_at", "name", "email", "phone", "organisation", "message")
        export_order = fields


class SubscriberResource(resources.ModelResource):
    interests = fields.Field(
        attribute="interests",
        column_name="interests",
        widget=ManyToManyWidget(PracticeArea, field="name", separator="|"),
    )

    class Meta:
        model = Subscriber
        import_id_fields = ("email",)
        fields = ("email", "name", "status", "interests", "created_at", "confirmed_at", "unsubscribed_at")
        export_order = fields
        skip_unchanged = True
