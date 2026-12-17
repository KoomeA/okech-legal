from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group, User
from solo.admin import SingletonModelAdmin
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .admin_base import BaseAdmin
from .models import Page, Redirect, SiteSettings

# Re-register auth models so they use the Unfold look.
admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass


@admin.register(SiteSettings)
class SiteSettingsAdmin(SingletonModelAdmin, BaseAdmin):
    fieldsets = (
        ("Firm", {"classes": ["tab"], "fields": ("firm_name", "tagline")}),
        (
            "Home page",
            {
                "classes": ["tab"],
                "fields": (
                    "hero_title",
                    "hero_subtitle",
                    "highlights",
                    "about_heading",
                    "about_body",
                    "founder",
                    "founder_quote",
                    "founder_message",
                ),
            },
        ),
        ("Office", {"classes": ["tab"], "fields": ("address", "map_embed_url", "office_hours")}),
        (
            "Contact",
            {
                "classes": ["tab"],
                "fields": ("primary_phone", "secondary_phone", "whatsapp_number", "primary_email", "secondary_email"),
            },
        ),
        ("Social", {"classes": ["tab"], "fields": ("linkedin_url", "x_url")}),
        ("Firm profile", {"classes": ["tab"], "fields": ("firm_profile",)}),
    )


@admin.register(Page)
class PageAdmin(BaseAdmin):
    list_display = ("title", "slug", "is_published", "show_in_footer", "updated_at")
    list_filter = ("is_published", "show_in_footer")
    search_fields = ("title", "body")
    prepopulated_fields = {"slug": ("title",)}  # noqa: RUF012
    fieldsets = (
        ("Content", {"classes": ["tab"], "fields": ("title", "slug", "intro", "body")}),
        ("Visibility", {"classes": ["tab"], "fields": ("is_published", "show_in_footer", "seo_description")}),
    )


@admin.register(Redirect)
class RedirectAdmin(BaseAdmin):
    list_display = ("old_path", "new_path", "is_permanent", "created_at")
    list_filter = ("is_permanent",)
    search_fields = ("old_path", "new_path")
