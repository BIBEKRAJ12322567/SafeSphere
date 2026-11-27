from django.db import models
from django.utils.text import slugify

from config.choices import (
    DisasterStatus,
    DisasterType,
    PUNJAB_DISTRICTS,
    Severity,
)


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
