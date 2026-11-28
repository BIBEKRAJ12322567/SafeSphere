from django.conf import settings
from django.db import models

from config.choices import Availability, PUNJAB_DISTRICTS, ResourceAvailability, ResourceType
from core.validators import validate_phone_number


class Resource(models.Model):
    """A searchable directory entry: shelter, hospital, food/water point, etc."""

    name = models.CharField(max_length=150)
    resource_type = models.CharField(max_length=20, choices=ResourceType.choices)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS)
    address = models.CharField(max_length=255)
    contact_number = models.CharField(max_length=15, validators=[validate_phone_number])
    availability_notes = models.TextField(blank=True)
    availability_status = models.CharField(
        max_length=20,
        choices=ResourceAvailability.choices,
        default=ResourceAvailability.AVAILABLE,
    )
    capacity = models.PositiveIntegerField(null=True, blank=True)
    # Nullable from the first migration so the conditional Phase 9 map adds no migration.
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "-pk"]
        indexes = [
            models.Index(fields=["resource_type", "district"], name="resource_type_district_idx")
        ]

    def __str__(self):
        return f"{self.name} ({self.get_resource_type_display()})"


class VolunteerProfile(models.Model):
    """One-to-one volunteer details created by the separate Phase 7 form."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="volunteer_profile",
    )
    skills = models.TextField()
    availability = models.CharField(max_length=20, choices=Availability.choices, default=Availability.ANY)
    preferred_district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS, blank=True)
    phone = models.CharField(max_length=15, blank=True, validators=[validate_phone_number])
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Volunteer profile"
        verbose_name_plural = "Volunteer profiles"

    def __str__(self):
        return f"Volunteer: {self.user.username}"
