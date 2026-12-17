from django.db import models
from unfold.admin import ModelAdmin


class BaseAdmin(ModelAdmin):
    """Shared defaults for the dashboard's model admins."""

    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True
    list_per_page = 50

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        # Treat scheme-less URLs as https (Django 6 default; avoids a deprecation warning).
        if isinstance(db_field, models.URLField):
            kwargs.setdefault("assume_scheme", "https")
        return super().formfield_for_dbfield(db_field, request, **kwargs)
