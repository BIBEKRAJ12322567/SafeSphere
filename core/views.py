from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from config.choices import AlertStatus
from disasters.models import Alert

from .dashboard import dashboard_context, site_counts

LAST_VISIT_COOKIE = "last_visit"
LAST_VISIT_MAX_AGE = 30 * 24 * 60 * 60  # 30 days (SRS FR-13.3)


def _read_last_visit(request):
    """Return a timezone-aware datetime from the cookie, or None if absent/invalid."""
    raw = request.COOKIES.get(LAST_VISIT_COOKIE)
    if not raw:
        return None
    parsed = parse_datetime(raw)
    if parsed is None:
        return None
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed)
    # Always hand the template a local (Asia/Kolkata) value before formatting.
    return timezone.localtime(parsed)


def home(request):
    """Public landing page: site-wide counts plus a last-visit cookie message."""
    response = render(
        request,
        "home.html",
        {
            "counts": site_counts(),
            "last_visit": _read_last_visit(request),
            "recent_alerts": Alert.objects.filter(status=AlertStatus.ACTIVE)[:5],
        },
    )
    response.set_cookie(
        LAST_VISIT_COOKIE,
        timezone.now().isoformat(),
        max_age=LAST_VISIT_MAX_AGE,
        samesite="Lax",
        httponly=True,
    )
    return response


@login_required
def dashboard(request):
    """Protected, role-aware dashboard driven entirely by ORM queries."""
    return render(request, "dashboard.html", dashboard_context(request.user))


def error_404(request, exception):
    return render(request, "404.html", status=404)


def error_403(request, exception):
    return render(request, "403.html", status=403)


def error_500(request):
    """FR-14.3: standalone template, no request context processors, no DB queries."""
    return HttpResponse(render_to_string("500.html"), status=500)
