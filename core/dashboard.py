"""ORM-only dashboard figures and role-aware lists (SRS FR-2.1–FR-2.5).

Every number is computed from the database on each request. No hard-coded
values, and non-admin users never receive another user's reports or requests.
"""

from django.db.models import Count, Q

from config.choices import (
    AlertStatus,
    CheckInStatus,
    DamageReportStatus,
    EmergencyReportStatus,
    HazardReportStatus,
    HelpRequestStatus,
)
from disasters.models import Alert, RecoveryUpdate, SafetyCheckIn
from reports.models import (
    DamageReport,
    EmergencyReport,
    HazardReport,
    HelpRequest,
)
from resources.models import VolunteerProfile


def is_admin(user):
    """Admin authority from Django Group permissions, never Profile.role."""
    return user.is_authenticated and user.has_perm("reports.view_emergencyreport")


def is_volunteer(user):
    return user.is_authenticated and user.groups.filter(name="Volunteer").exists()


def site_counts():
    report_stats = EmergencyReport.objects.aggregate(
        total=Count("id"),
        sos=Count("id", filter=Q(is_sos=True)),
    )
    return {
        "active_alerts": Alert.objects.filter(status=AlertStatus.ACTIVE).count(),
        "total_reports": report_stats["total"],
        "sos_reports": report_stats["sos"],
        "volunteers": VolunteerProfile.objects.count(),
        "open_help": HelpRequest.objects.exclude(status=HelpRequestStatus.FULFILLED).count(),
    }


def dashboard_context(user):
    counts = site_counts()
    admin = is_admin(user)

    recent_alerts = (
        Alert.objects.select_related("disaster")
        .order_by("-created_at", "-pk")[:5]
    )

    reports = EmergencyReport.objects.select_related("reporter").order_by(
        "-is_sos", "-created_at", "-pk"
    )
    if not admin:
        reports = reports.filter(reporter=user)
    recent_reports = reports[:5]

    context = {
        "counts": counts,
        "recent_alerts": recent_alerts,
        "recent_reports": recent_reports,
        "is_admin": admin,
        "is_volunteer": is_volunteer(user),
        "recent_updates": (
            RecoveryUpdate.objects.select_related("disaster")
            .order_by("-created_at", "-pk")[:5]
        ),
    }

    if admin:
        context["pending_reports"] = (
            EmergencyReport.objects.filter(status=EmergencyReportStatus.PENDING)
            .select_related("reporter")
            .order_by("-is_sos", "-created_at", "-pk")[:5]
        )
        context["pending_requests"] = (
            HelpRequest.objects.filter(status=HelpRequestStatus.PENDING)
            .select_related("requester")
            .order_by("-created_at", "-pk")[:5]
        )
        context["admin_counts"] = {
            "open_hazards": HazardReport.objects.exclude(
                status__in=[HazardReportStatus.FIXED, HazardReportStatus.REJECTED]
            ).count(),
            "open_damages": DamageReport.objects.exclude(
                status=DamageReportStatus.CLOSED
            ).count(),
        }
        context["checkin_counts"] = (
            SafetyCheckIn.objects.values("disaster__name")
            .annotate(
                safe=Count("id", filter=Q(status=CheckInStatus.SAFE)),
                need_help=Count("id", filter=Q(status=CheckInStatus.NEED_HELP)),
            )
            .order_by("disaster__name")
        )
    else:
        context["own_reports"] = (
            EmergencyReport.objects.filter(reporter=user)
            .order_by("-created_at", "-pk")[:5]
        )
        context["own_requests"] = (
            HelpRequest.objects.filter(requester=user)
            .order_by("-created_at", "-pk")[:5]
        )
    return context
