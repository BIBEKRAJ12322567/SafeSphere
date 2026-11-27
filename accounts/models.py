from django.conf import settings
from django.db import models

from config.choices import PUNJAB_DISTRICTS, Role


class Profile(models.Model):
    """Display-only role and contact details for the standard Django User.

    Permissions come from Django Groups, never from ``role`` (FR-1.5).
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CITIZEN)
    phone = models.CharField(max_length=15, blank=True)
    address = models.CharField(max_length=255, blank=True)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User profile"
        verbose_name_plural = "User profiles"

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
