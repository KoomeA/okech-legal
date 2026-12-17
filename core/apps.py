from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Site"

    def ready(self):
        from .supabase import on_post_migrate

        # Runs once, after all apps have migrated.
        post_migrate.connect(on_post_migrate, sender=self, dispatch_uid="core.supabase_lockdown")
