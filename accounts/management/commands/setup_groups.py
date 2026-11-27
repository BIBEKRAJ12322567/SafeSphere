"""Create the three role groups and their permissions. Safe to run repeatedly."""

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from accounts.permissions import ADMIN_APPS, GROUP_PERMISSIONS


def resolve_permissions(specs):
    """Return (found permissions, missing specs) for (app_label, codename) pairs."""
    found, missing = [], []
    for app_label, codename in specs:
        permission = Permission.objects.filter(
            content_type__app_label=app_label,
            codename=codename,
        ).first()
        if permission is None:
            missing.append(f"{app_label}.{codename}")
        else:
            found.append(permission)
    return found, missing


class Command(BaseCommand):
    help = "Create Citizen, Volunteer and Admin groups with the correct permissions."

    def handle(self, *args, **options):
        all_missing = set()

        for group_name, specs in GROUP_PERMISSIONS.items():
            permissions, missing = resolve_permissions(specs)
            group, _created = Group.objects.get_or_create(name=group_name)
            group.permissions.set(permissions)
            all_missing.update(missing)
            self.stdout.write(
                self.style.SUCCESS(
                    f"{group_name}: {len(permissions)} permissions"
                )
            )

        admin_permissions = list(
            Permission.objects.filter(content_type__app_label__in=ADMIN_APPS)
        )
        admin_group, _created = Group.objects.get_or_create(name="Admin")
        admin_group.permissions.set(admin_permissions)
        self.stdout.write(
            self.style.SUCCESS(f"Admin: {len(admin_permissions)} permissions")
        )

        if all_missing:
            self.stdout.write(
                self.style.WARNING(
                    "Permissions not found yet (run again after their app's migrations): "
                    + ", ".join(sorted(all_missing))
                )
            )
        self.stdout.write(self.style.SUCCESS("Groups are up to date."))
