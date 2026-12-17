"""Dashboard roles, kept in sync after every migrate.

- Editors (partners): manage all content, publish insights, handle leads and settings.
- Contributors: write insights and submit them for review; cannot publish.
- Client care: handle enquiries, profile downloads and subscribers.

Superusers keep every permission. Assign people to groups under
Settings → Groups / Users. Permissions added here are granted, never removed,
so changes made in the dashboard are kept.
"""

from django.contrib.auth.management import create_permissions
from django.contrib.auth.models import Group, Permission

ALL = ("add", "change", "delete", "view")

ROLES = {
    "Editors": {
        "firm": {"practicearea": ALL, "service": ALL, "sector": ALL, "teammember": ALL},
        "insights": {"insight": (*ALL, "publish"), "tag": ALL},
        "leads": {"enquiry": ALL, "profiledownload": ("view", "delete"), "subscriber": ALL},
        "core": {"sitesettings": ("view", "change"), "redirect": ALL, "page": ALL},
    },
    "Contributors": {
        "firm": {"practicearea": ("view",), "sector": ("view",), "teammember": ("view",)},
        "insights": {"insight": ALL, "tag": ("add", "change", "view")},
    },
    "Client care": {
        "firm": {"practicearea": ("view",)},
        "leads": {"enquiry": ("change", "view"), "profiledownload": ("view",), "subscriber": ("add", "change", "view")},
    },
}


def codename(action, model):
    return f"{action}_{model}"


def sync_roles(apps_registry=None, verbosity=0):
    from django.apps import apps as global_apps

    registry = apps_registry or global_apps
    # Permissions are normally created per app *after* that app's post_migrate;
    # create them all now so every role can be filled in one pass.
    for app_config in registry.get_app_configs():
        create_permissions(app_config, verbosity=0)

    for group_name, apps in ROLES.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        wanted = []
        for app_label, models in apps.items():
            for model, actions in models.items():
                for action in actions:
                    wanted.append(
                        (app_label, codename("publish", "insight") if action == "publish" else codename(action, model))
                    )
        perms = Permission.objects.filter(
            content_type__app_label__in={a for a, _ in wanted}, codename__in={c for _, c in wanted}
        ).select_related("content_type")
        found = {(p.content_type.app_label, p.codename): p for p in perms}
        missing = [w for w in wanted if w not in found]
        if missing and verbosity:
            print(f"Role {group_name}: missing permissions {missing}")  # noqa: T201
        group.permissions.add(*(found[w] for w in wanted if w in found))


def on_post_migrate(sender, verbosity=0, **kwargs):
    sync_roles(verbosity=verbosity)
