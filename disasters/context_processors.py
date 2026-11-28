"""Site-wide critical alert banner data (SRS FR-3.5 and FR-13.1).

The SRS says the banner shows the latest active alert; this implementation shows the
latest **critical** active alerts, as requested by the team. Dismissed alert
IDs are kept in the session so the banner stays hidden for that session.
"""

from config.choices import AlertStatus, Severity

from .models import Alert


def alert_banner(request):
    session = getattr(request, "session", {})
    dismissed = set(session.get("dismissed_alert_ids", []))
    alerts = (
        Alert.objects.filter(status=AlertStatus.ACTIVE, severity=Severity.CRITICAL)
        .exclude(pk__in=dismissed)
        .select_related("disaster")
        .order_by("-created_at")[:3]
    )
    return {"banner_alerts": alerts}
