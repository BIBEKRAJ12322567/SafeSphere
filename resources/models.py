from django.conf import settings
from django.db import models

from config.choices import (
    Availability,
    PUNJAB_DISTRICTS,
    ResourceAvailability,
    ResourceType,
    VolunteerTaskStatus,
)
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
    occupied_capacity = models.PositiveIntegerField(default=0)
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

    @property
    def available_capacity(self):
        if self.capacity is None:
            return None
        return max(0, self.capacity - self.occupied_capacity)

    @property
    def occupancy_percent(self):
        if not self.capacity:
            return 0
        return min(100, int(round((self.occupied_capacity / self.capacity) * 100)))

    @property
    def occupancy_label(self):
        if not self.capacity:
            return self.get_availability_status_display()
        pct = self.occupancy_percent
        if pct >= 100:
            return "Full"
        if pct >= 75:
            return "Filling Fast"
        return "Available"

    def sync_availability_from_capacity(self):
        """Update availability_status automatically based on capacity vs occupied_capacity."""
        if not self.capacity:
            return
        if self.occupied_capacity >= self.capacity:
            self.availability_status = ResourceAvailability.FULL
        elif self.occupied_capacity / self.capacity >= 0.75:
            self.availability_status = ResourceAvailability.LIMITED
        else:
            self.availability_status = ResourceAvailability.AVAILABLE

    def __str__(self):
        return f"{self.name} ({self.get_resource_type_display()})"


class VolunteerProfile(models.Model):
    """One-to-one volunteer details created by the separate registration form."""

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


class VolunteerTask(models.Model):
    """Admin assignment of a volunteer to a help request (FR-8.3)."""

    volunteer = models.ForeignKey(
        VolunteerProfile, on_delete=models.CASCADE, related_name="tasks"
    )
    help_request = models.ForeignKey(
        "reports.HelpRequest", on_delete=models.CASCADE, related_name="volunteer_tasks"
    )
    status = models.CharField(
        max_length=20,
        choices=VolunteerTaskStatus.choices,
        default=VolunteerTaskStatus.ASSIGNED,
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["volunteer", "help_request"],
                name="unique_volunteer_help_request",
            )
        ]
        ordering = ["-assigned_at", "-pk"]

    def __str__(self):
        return f"{self.volunteer.user.username} → request #{self.help_request_id} ({self.get_status_display()})"
