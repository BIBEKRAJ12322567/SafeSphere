from django.conf import settings
from django.db import models
from django.utils.text import slugify

from config.choices import (
    CheckInStatus,
    ContactCategory,
    DisasterStatus,
    DisasterType,
    PUNJAB_DISTRICTS,
    Severity,
)
from core.validators import validate_phone_number


class Disaster(models.Model):
    """A disaster event published by an Admin (Must-tier, Phase 4)."""

    name = models.CharField(max_length=150)
    disaster_type = models.CharField(max_length=20, choices=DisasterType.choices)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS, blank=True)
    location = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MEDIUM)
    status = models.CharField(
        max_length=10, choices=DisasterStatus.choices, default=DisasterStatus.ACTIVE
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["status"], name="disaster_status_idx")]

    def __str__(self):
        return self.name


class Alert(models.Model):
    """A time-bound warning linked to a Disaster (Must-tier, Phase 4)."""

    disaster = models.ForeignKey(
        Disaster, on_delete=models.CASCADE, related_name="alerts"
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    affected_location = models.CharField(max_length=255, blank=True)
    instructions = models.TextField()
    severity = models.CharField(max_length=10, choices=Severity.choices)
    status = models.CharField(
        max_length=10, choices=DisasterStatus.choices, default=DisasterStatus.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [
            models.Index(fields=["status", "-created_at"], name="alert_status_created_idx")
        ]

    def __str__(self):
        return self.title


class SafetyGuide(models.Model):
    """Admin-authored guidance filtered by disaster type (Must-tier, Phase 4)."""

    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    disaster_type = models.CharField(max_length=20, choices=DisasterType.choices)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def save(self, *args, **kwargs):
        """Auto-fill a unique slug from the title (team addition to the SRS)."""
        if not self.slug:
            base = slugify(self.title)[:150] or "guide"
            slug, number = base, 2
            while (
                type(self)
                .objects.filter(slug=slug)
                .exclude(pk=self.pk)
                .exists()
            ):
                suffix = f"-{number}"
                slug = f"{base[: 160 - len(suffix)]}{suffix}"
                number += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# Should-tier models
# ---------------------------------------------------------------------------

class ChecklistItem(models.Model):
    """An Admin-defined preparation task belonging to a SafetyGuide (FR-9.1)."""

    guide = models.ForeignKey(
        SafetyGuide, on_delete=models.CASCADE, related_name="checklist_items"
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["guide", "sort_order", "title"]

    def __str__(self):
        return f"{self.guide.title}: {self.title}"


class UserChecklistProgress(models.Model):
    """One tick per user per checklist item (FR-9.2)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="checklist_progress"
    )
    item = models.ForeignKey(
        ChecklistItem, on_delete=models.CASCADE, related_name="progress"
    )
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item"], name="unique_user_checklist_item"
            )
        ]

    def __str__(self):
        return f"{self.user.username}: {self.item.title}"


class EmergencyContact(models.Model):
    """Emergency services directory entry (Police, Fire, Ambulance, ...)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="emergency_contacts",
    )
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, validators=[validate_phone_number])
    category = models.CharField(max_length=20, choices=ContactCategory.choices)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"


class SafetyCheckIn(models.Model):
    """One Safe / Need Help check-in per user per disaster (FR-10.2)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="check_ins"
    )
    disaster = models.ForeignKey(
        Disaster, on_delete=models.CASCADE, related_name="check_ins"
    )
    status = models.CharField(
        max_length=20, choices=CheckInStatus.choices, default=CheckInStatus.SAFE
    )
    note = models.TextField(blank=True)
    checked_in_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "disaster"], name="unique_user_disaster_checkin"
            )
        ]
        ordering = ["-checked_in_at"]

    def __str__(self):
        return f"{self.user.username}: {self.disaster.name} ({self.get_status_display()})"


class RecoveryUpdate(models.Model):
    """Admin-published recovery progress linked to a disaster (FR-12.x)."""

    disaster = models.ForeignKey(
        Disaster, on_delete=models.CASCADE, related_name="recovery_updates"
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.title


class MissingPerson(models.Model):
    """Missing person notice posted during an emergency."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="missing_person_notices",
    )
    disaster = models.ForeignKey(
        Disaster,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="missing_persons",
    )
    full_name = models.CharField(max_length=150)
    age = models.PositiveIntegerField(null=True, blank=True)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS)
    last_seen_location = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    contact_phone = models.CharField(
        max_length=15, validators=[validate_phone_number], blank=True
    )
    is_found = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["is_found", "-created_at", "-pk"]

    def __str__(self):
        status = "Found" if self.is_found else "Missing"
        return f"{self.full_name} ({status})"
