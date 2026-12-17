from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group, User
from django.db import models
from solo.admin import SingletonModelAdmin
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import SiteSettings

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
class SiteSettingsAdmin(SingletonModelAdmin, ModelAdmin):
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        # Treat scheme-less URLs as https (Django 6 default).
        if isinstance(db_field, models.URLField):
            kwargs.setdefault("assume_scheme", "https")
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    fieldsets = (
        ("Firm", {"fields": ("firm_name", "tagline")}),
        ("Office", {"fields": ("address", "map_embed_url", "office_hours")}),
        (
            "Contact",
            {"fields": ("primary_phone", "secondary_phone", "whatsapp_number", "primary_email", "secondary_email")},
        ),
        ("Social", {"fields": ("linkedin_url", "x_url")}),
    )
