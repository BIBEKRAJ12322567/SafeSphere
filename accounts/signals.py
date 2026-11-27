"""Keep Profile and Group membership in sync (FR-1.3; groups from FR-1.7)."""

from django.contrib.auth.models import Group, User
from django.db.models.signals import post_save
from django.dispatch import receiver

from config.choices import Role

from .models import Profile

ROLE_GROUPS = {
    Role.CITIZEN: "Citizen",
    Role.VOLUNTEER: "Volunteer",
    Role.ADMIN: "Admin",
}
ROLE_GROUP_NAMES = ("Citizen", "Volunteer", "Admin")


@receiver(post_save, sender=User)
def create_profile_for_new_user(sender, instance, created, **kwargs):
    """Every User gets exactly one Profile, including users made in the shell."""
    if created:
        Profile.objects.get_or_create(user=instance)


@receiver(post_save, sender=Profile)
def sync_user_role_group(sender, instance, created, **kwargs):
    """Move a non-staff user between Citizen/Volunteer groups when role changes."""
    user = instance.user
    if user.is_superuser or user.is_staff:
        return  # FR-1.3: never overwrite an Admin/superuser's groups

    target = ROLE_GROUPS.get(instance.role)
    groups = {name: Group.objects.filter(name=name).first() for name in ROLE_GROUP_NAMES}

    for name in ("Citizen", "Volunteer"):
        group = groups.get(name)
        if group is not None and name != target:
            user.groups.remove(group)

    if target and groups.get(target) is not None:
        user.groups.add(groups[target])
