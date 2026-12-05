from django.conf import settings
from django.db import models

from config.choices import (
    DamageCategory,
    DamageReportStatus,
    DisasterType,
    EmergencyReportStatus,
    HazardCategory,
    HazardReportStatus,
    HelpCategory,
    HelpRequestStatus,
    PUNJAB_DISTRICTS,
    Severity,
)
from core.validators import validate_phone_number, validate_report_image


class EmergencyReport(models.Model):
    """Citizen emergency report, optionally flagged as one-click SOS (Must-tier)."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="emergency_reports",
    )
    title = models.CharField(max_length=150)
    disaster_type = models.CharField(max_length=20, choices=DisasterType.choices)
    description = models.TextField()
    location = models.CharField(max_length=255)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS, blank=True)
    severity = models.CharField(max_length=10, choices=Severity.choices)
    contact_phone = models.CharField(
        max_length=15, validators=[validate_phone_number], blank=True
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    disaster = models.ForeignKey(
        "disasters.Disaster",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="emergency_reports",
    )
    is_sos = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=EmergencyReportStatus.choices,
        default=EmergencyReportStatus.PENDING,
    )
    photo = models.ImageField(
        upload_to="reports/emergency/",
        validators=[validate_report_image],
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # SOS reports are always listed before ordinary reports (FR-5.7).
        ordering = ["-is_sos", "-created_at", "-pk"]
        indexes = [
            models.Index(fields=["is_sos", "-created_at"], name="report_sos_created_idx"),
            models.Index(fields=["status", "-created_at"], name="report_status_created_idx"),
        ]

    def __str__(self):
        prefix = "SOS: " if self.is_sos else ""
        return f"{prefix}{self.title}"


class HelpRequest(models.Model):
    """A request for practical help; many volunteers may serve one request."""

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="help_requests",
    )
    category = models.CharField(max_length=20, choices=HelpCategory.choices)
    description = models.TextField()
    location = models.CharField(max_length=255)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS, blank=True)
    people_affected = models.PositiveIntegerField(default=1)
    severity = models.CharField(max_length=10, choices=Severity.choices)
    contact_phone = models.CharField(
        max_length=15, validators=[validate_phone_number], blank=True
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=HelpRequestStatus.choices,
        default=HelpRequestStatus.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["status", "-created_at"], name="help_status_created_idx")]

    def __str__(self):
        return f"{self.get_category_display()} help at {self.location}"


class HazardReport(models.Model):
    """A dangerous condition reported by a signed-in user (Should-tier)."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="hazard_reports"
    )
    title = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=HazardCategory.choices)
    description = models.TextField()
    severity = models.CharField(max_length=10, choices=Severity.choices)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS)
    location = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    photo = models.ImageField(
        upload_to="reports/hazard/", validators=[validate_report_image], blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=HazardReportStatus.choices,
        default=HazardReportStatus.REPORTED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["status", "-created_at"], name="hazard_status_created_idx")]

    def __str__(self):
        return self.title


class DamageReport(models.Model):
    """Damage caused by a disaster, reported by a signed-in user (Should-tier)."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="damage_reports"
    )
    category = models.CharField(max_length=20, choices=DamageCategory.choices)
    description = models.TextField()
    severity = models.CharField(max_length=10, choices=Severity.choices)
    district = models.CharField(max_length=60, choices=PUNJAB_DISTRICTS)
    location = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    disaster = models.ForeignKey(
        "disasters.Disaster",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="damage_reports",
    )
    photo = models.ImageField(
        upload_to="reports/damage/", validators=[validate_report_image], blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=DamageReportStatus.choices,
        default=DamageReportStatus.SUBMITTED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        indexes = [models.Index(fields=["status", "-created_at"], name="damage_status_created_idx")]

    def __str__(self):
        return f"{self.get_category_display()} damage at {self.location}"
