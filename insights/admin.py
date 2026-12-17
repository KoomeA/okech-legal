from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from unfold.contrib.filters.admin import ChoicesDropdownFilter, RangeDateFilter, RelatedDropdownFilter
from unfold.decorators import action, display

from core.admin_base import BaseAdmin

from .models import Insight, Tag
from .preview import preview_url

PUBLISH_PERMISSION = "insights.publish_insight"
CONTRIBUTOR_STATUSES = {Insight.Status.DRAFT, Insight.Status.IN_REVIEW}


def can_publish(user):
    return user.has_perm(PUBLISH_PERMISSION)


@admin.register(Tag)
class TagAdmin(BaseAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


class InsightAdminForm(forms.ModelForm):
    class Meta:
        model = Insight
        fields = "__all__"  # noqa: DJ007 - fields are laid out by the admin's fieldsets
        widgets = {  # noqa: RUF012
            "excerpt": forms.Textarea(attrs={"rows": 3}),
            "key_takeaways": forms.Textarea(attrs={"rows": 4}),
            "seo_description": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None and not can_publish(user) and "status" in self.fields:
            self.fields["status"].choices = [c for c in Insight.Status.choices if c[0] in CONTRIBUTOR_STATUSES]
            self.fields["status"].help_text = "Submit for review when ready. An editor publishes it."

    def clean_status(self):
        status = self.cleaned_data["status"]
        if self.user is not None and not can_publish(self.user) and status not in CONTRIBUTOR_STATUSES:
            raise forms.ValidationError("Only editors can publish or archive insights.")
        return status


@admin.register(Insight)
class InsightAdmin(BaseAdmin):
    form = InsightAdminForm
    list_display = ("title", "type", "status_badge", "published_at", "is_featured", "author_names")
    list_filter = (
        ("status", ChoicesDropdownFilter),
        ("type", ChoicesDropdownFilter),
        ("practice_areas", RelatedDropdownFilter),
        ("authors", RelatedDropdownFilter),
        "is_featured",
        ("published_at", RangeDateFilter),
    )
    search_fields = ("title", "excerpt", "body")
    date_hierarchy = "published_at"
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("authors", "practice_areas", "sectors", "tags")
    readonly_fields = ("reading_time", "created_by", "updated_by", "created_at", "updated_at")
    actions = ["publish_now", "send_to_draft", "archive", "toggle_featured"]
    actions_detail = ["open_preview"]
    fieldsets = (
        (
            "Content",
            {
                "classes": ["tab"],
                "fields": (
                    "title",
                    "slug",
                    "type",
                    "excerpt",
                    "body",
                    "key_takeaways",
                    ("hero_image", "hero_image_alt"),
                    "image_credit",
                    "attachment",
                ),
            },
        ),
        ("Classification", {"classes": ["tab"], "fields": ("authors", "practice_areas", "sectors", "tags")}),
        (
            "Publishing",
            {
                "classes": ["tab"],
                "fields": ("status", "published_at", "is_featured", "reading_time"),
            },
        ),
        ("SEO", {"classes": ["tab"], "fields": ("seo_title", "seo_description", "og_image")}),
        ("History", {"classes": ["tab"], "fields": ("created_by", "created_at", "updated_by", "updated_at")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("authors")

    def get_form(self, request, obj=None, change=False, **kwargs):
        form_class = super().get_form(request, obj, change, **kwargs)

        class RequestForm(form_class):
            def __init__(self, *args, **inner_kwargs):
                super().__init__(*args, user=request.user, **inner_kwargs)

        return RequestForm

    # -- permissions ---------------------------------------------------------
    def has_publish_permission(self, request):
        return can_publish(request.user)

    def has_change_permission(self, request, obj=None):
        allowed = super().has_change_permission(request, obj)
        # Contributors cannot edit what is already live or archived.
        if allowed and obj is not None and not can_publish(request.user):
            return obj.status in CONTRIBUTOR_STATUSES
        return allowed

    def has_delete_permission(self, request, obj=None):
        allowed = super().has_delete_permission(request, obj)
        if allowed and obj is not None and not can_publish(request.user):
            return obj.status in CONTRIBUTOR_STATUSES
        return allowed

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    # -- list columns --------------------------------------------------------
    @display(
        description="Status",
        ordering="status",
        label={
            "Draft": "info",
            "In review": "warning",
            "Scheduled": "info",
            "Published": "success",
            "Archived": "danger",
        },
    )
    def status_badge(self, obj):
        return obj.display_status

    @display(description="Authors")
    def author_names(self, obj):
        return ", ".join(author.name for author in obj.authors.all())

    # -- actions -------------------------------------------------------------
    @action(description="Publish now", permissions=["publish"], icon="publish")
    def publish_now(self, request, queryset):
        now = timezone.now()
        count = 0
        for insight in queryset:
            insight.status = Insight.Status.PUBLISHED
            if not insight.published_at or insight.published_at > now:
                insight.published_at = now
            insight.updated_by = request.user
            insight.save()
            count += 1
        self.message_user(request, f"Published {count} insight(s).", messages.SUCCESS)

    @action(description="Move back to draft", permissions=["publish"], icon="edit_note")
    def send_to_draft(self, request, queryset):
        count = queryset.update(status=Insight.Status.DRAFT, updated_by=request.user, updated_at=timezone.now())
        self.message_user(request, f"Moved {count} insight(s) to draft.", messages.SUCCESS)

    @action(description="Archive", permissions=["publish"], icon="archive")
    def archive(self, request, queryset):
        count = queryset.update(status=Insight.Status.ARCHIVED, updated_by=request.user, updated_at=timezone.now())
        self.message_user(request, f"Archived {count} insight(s).", messages.SUCCESS)

    @action(description="Toggle featured", permissions=["publish"], icon="star")
    def toggle_featured(self, request, queryset):
        for insight in queryset:
            insight.is_featured = not insight.is_featured
            insight.save(update_fields=["is_featured", "updated_at"])
        self.message_user(request, "Updated featured insights.", messages.SUCCESS)

    @action(description="Preview", icon="visibility", attrs={"target": "_blank"})
    def open_preview(self, request, object_id):
        insight = get_object_or_404(Insight, pk=object_id)
        if not self.has_view_permission(request, insight):
            raise PermissionDenied
        return redirect(preview_url(insight))
