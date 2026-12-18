from django.contrib import admin, messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from import_export.admin import ExportActionModelAdmin, ImportExportModelAdmin
from unfold.contrib.filters.admin import ChoicesDropdownFilter, RangeDateFilter, RelatedDropdownFilter
from unfold.contrib.import_export.forms import ExportForm, ImportForm
from unfold.decorators import action, display

from core.admin_base import BaseAdmin

from .models import Enquiry, ProfileDownload, Subscriber
from .resources import EnquiryResource, ProfileDownloadResource, SubscriberResource

STATUS_COLOURS = {"New": "danger", "In progress": "warning", "Closed": "success"}


@admin.register(Enquiry)
class EnquiryAdmin(BaseAdmin, ExportActionModelAdmin):
    resource_classes = [EnquiryResource]
    export_form_class = ExportForm
    list_display = ("name", "subject_or_message", "practice_area", "status_badge", "assigned_to", "created_at")
    list_filter = (
        ("status", ChoicesDropdownFilter),
        ("practice_area", RelatedDropdownFilter),
        ("assigned_to", RelatedDropdownFilter),
        ("created_at", RangeDateFilter),
    )
    search_fields = ("name", "email", "phone", "organisation", "subject", "message")
    date_hierarchy = "created_at"
    list_select_related = ("practice_area", "assigned_to")
    readonly_fields = ("created_at", "updated_at", "source_path", "consent")
    actions = ["mark_in_progress", "mark_closed"]
    actions_row = ["assign_to_me"]
    actions_detail = ["assign_to_me_detail", "close_detail"]
    fieldsets = (
        (
            "Enquiry",
            {
                "fields": (
                    ("name", "email"),
                    ("phone", "organisation"),
                    "practice_area",
                    "subject",
                    "message",
                    ("source_path", "created_at"),
                    "consent",
                )
            },
        ),
        ("Handling", {"fields": ("status", "assigned_to", "notes", "updated_at")}),
    )

    @display(description="Status", ordering="status", label=STATUS_COLOURS)
    def status_badge(self, obj):
        return obj.get_status_display()

    @display(description="Subject")
    def subject_or_message(self, obj):
        text = obj.subject or obj.message
        return text[:70] + ("…" if len(text) > 70 else "")

    @action(description="Mark in progress", icon="pending")
    def mark_in_progress(self, request, queryset):
        count = queryset.update(status=Enquiry.Status.IN_PROGRESS)
        self.message_user(request, f"{count} enquiry(ies) marked in progress.", messages.SUCCESS)

    @action(description="Mark closed", icon="task_alt")
    def mark_closed(self, request, queryset):
        count = queryset.update(status=Enquiry.Status.CLOSED)
        self.message_user(request, f"{count} enquiry(ies) closed.", messages.SUCCESS)

    def _assign(self, request, object_id):
        enquiry = get_object_or_404(Enquiry, pk=object_id)
        enquiry.assigned_to = request.user
        if enquiry.status == Enquiry.Status.NEW:
            enquiry.status = Enquiry.Status.IN_PROGRESS
        enquiry.save(update_fields=["assigned_to", "status", "updated_at"])
        self.message_user(request, f"Assigned “{enquiry}” to you.", messages.SUCCESS)
        return enquiry

    @action(description="Assign to me", icon="person_add", permissions=["change"])
    def assign_to_me(self, request, object_id):
        self._assign(request, object_id)
        return redirect(request.headers.get("referer") or reverse("admin:leads_enquiry_changelist"))

    @action(description="Assign to me", icon="person_add", permissions=["change"])
    def assign_to_me_detail(self, request, object_id):
        self._assign(request, object_id)
        return redirect(reverse("admin:leads_enquiry_change", args=[object_id]))

    @action(description="Mark closed", icon="task_alt", permissions=["change"])
    def close_detail(self, request, object_id):
        Enquiry.objects.filter(pk=object_id).update(status=Enquiry.Status.CLOSED)
        self.message_user(request, "Enquiry closed.", messages.SUCCESS)
        return redirect(reverse("admin:leads_enquiry_change", args=[object_id]))


@admin.register(ProfileDownload)
class ProfileDownloadAdmin(BaseAdmin, ExportActionModelAdmin):
    resource_classes = [ProfileDownloadResource]
    export_form_class = ExportForm
    list_display = ("name", "email", "organisation", "phone", "created_at")
    list_filter = (("created_at", RangeDateFilter),)
    search_fields = ("name", "email", "organisation")
    date_hierarchy = "created_at"
    readonly_fields = ("name", "email", "phone", "organisation", "message", "consent", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(Subscriber)
class SubscriberAdmin(BaseAdmin, ImportExportModelAdmin):
    resource_classes = [SubscriberResource]
    import_form_class = ImportForm
    export_form_class = ExportForm
    list_display = ("email", "name", "status_badge", "created_at", "confirmed_at")
    list_filter = (("status", ChoicesDropdownFilter), ("interests", RelatedDropdownFilter))
    search_fields = ("email", "name")
    autocomplete_fields = ("interests",)
    readonly_fields = ("consent", "created_at", "confirmation_sent_at", "confirmed_at", "unsubscribed_at")
    fields = (
        "email",
        "name",
        "status",
        "interests",
        "consent",
        "created_at",
        "confirmation_sent_at",
        "confirmed_at",
        "unsubscribed_at",
    )

    @display(
        description="Status",
        ordering="status",
        label={"Pending confirmation": "warning", "Confirmed": "success", "Unsubscribed": "danger"},
    )
    def status_badge(self, obj):
        return obj.get_status_display()
