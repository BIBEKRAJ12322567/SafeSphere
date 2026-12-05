from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_POST

from config.choices import EmergencyReportStatus, HazardReportStatus, PUNJAB_DISTRICTS
from reports.models import EmergencyReport, HazardReport
from resources.models import Resource

from .dashboard import dashboard_context, site_counts
from .districts import PUNJAB_CENTER, district_coords
from .models import Notification
from .weather import fetch_district_weather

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


def _weather_district(request):
    """Pick session preferred district, else user's profile district, else Ludhiana."""
    preferred = request.session.get("preferred_district", "")
    if preferred:
        return preferred
    if request.user.is_authenticated:
        profile = getattr(request.user, "profile", None)
        if profile and profile.district:
            return profile.district
    return "ludhiana"


def home(request):
    """Public landing page: site-wide counts plus a last-visit cookie message."""
    preferred = _weather_district(request)
    response = render(
        request,
        "home.html",
        {
            "counts": site_counts(),
            "last_visit": _read_last_visit(request),
            "weather": fetch_district_weather(preferred),
            "weather_districts": PUNJAB_DISTRICTS,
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
    ctx = dashboard_context(request.user)
    preferred = _weather_district(request)
    ctx["weather"] = fetch_district_weather(preferred)
    ctx["weather_districts"] = PUNJAB_DISTRICTS
    return render(request, "dashboard.html", ctx)


def live_map(request):
    """Interactive Leaflet map of shelters, active emergency reports, and hazards."""
    preferred = request.session.get("preferred_district", "")
    center = district_coords(preferred)
    return render(
        request,
        "core/live_map.html",
        {
            "center_lat": center[0],
            "center_lng": center[1],
            "preferred_district": preferred,
        },
    )


def live_map_data(request):
    """JSON feed for the interactive map (privacy-safe: no reporter phones/usernames)."""
    resources_data = []
    for res in Resource.objects.all():
        has_exact = res.latitude is not None and res.longitude is not None
        lat, lng = (
            (float(res.latitude), float(res.longitude))
            if has_exact
            else district_coords(res.district)
        )
        resources_data.append(
            {
                "id": res.pk,
                "name": res.name,
                "type": res.get_resource_type_display(),
                "district": res.get_district_display(),
                "address": res.address,
                "status": res.availability_status,
                "status_label": res.occupancy_label,
                "occupied": res.occupied_capacity,
                "capacity": res.capacity,
                "lat": lat,
                "lng": lng,
                "approximate": not has_exact,
                "url": reverse("resources:resource_detail", kwargs={"pk": res.pk}),
            }
        )

    reports_data = []
    active_reports = EmergencyReport.objects.exclude(
        status=EmergencyReportStatus.RESOLVED
    )[:100]
    for rep in active_reports:
        has_exact = rep.latitude is not None and rep.longitude is not None
        lat, lng = (
            (float(rep.latitude), float(rep.longitude))
            if has_exact
            else district_coords(rep.district)
        )
        reports_data.append(
            {
                "id": rep.pk,
                "title": rep.title,
                "disaster_type": rep.get_disaster_type_display(),
                "severity": rep.severity,
                "severity_label": rep.get_severity_display(),
                "status_label": rep.get_status_display(),
                "is_sos": rep.is_sos,
                "district": rep.get_district_display() if rep.district else "Punjab",
                "location": rep.location,
                "lat": lat,
                "lng": lng,
                "approximate": not has_exact,
            }
        )

    hazards_data = []
    active_hazards = HazardReport.objects.exclude(
        status__in=[HazardReportStatus.FIXED, HazardReportStatus.REJECTED]
    )[:100]
    for haz in active_hazards:
        has_exact = haz.latitude is not None and haz.longitude is not None
        lat, lng = (
            (float(haz.latitude), float(haz.longitude))
            if has_exact
            else district_coords(haz.district)
        )
        hazards_data.append(
            {
                "id": haz.pk,
                "title": haz.title,
                "category": haz.get_category_display(),
                "severity_label": haz.get_severity_display(),
                "status_label": haz.get_status_display(),
                "district": haz.get_district_display(),
                "location": haz.location,
                "lat": lat,
                "lng": lng,
                "approximate": not has_exact,
            }
        )

    return JsonResponse(
        {
            "center": {"lat": PUNJAB_CENTER[0], "lng": PUNJAB_CENTER[1]},
            "resources": resources_data,
            "reports": reports_data,
            "hazards": hazards_data,
        }
    )


@login_required
def notification_list(request):
    """List the signed-in user's in-app notifications."""
    qs = Notification.objects.filter(recipient=request.user)
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(
        request,
        "core/notifications.html",
        {"page_obj": page_obj, "notifications": page_obj.object_list},
    )


@login_required
@require_POST
def notification_read(request, pk):
    """Mark one notification read and follow its link if present."""
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not notif.is_read:
        notif.is_read = True
        notif.save(update_fields=["is_read"])
    if notif.link.startswith("/"):
        return redirect(notif.link)
    return redirect("core:notification_list")


@login_required
@require_POST
def notification_mark_all(request):
    """Mark all unread notifications for the user as read."""
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return redirect("core:notification_list")


@login_required
def notification_unread_count(request):
    """Lightweight JSON endpoint for navbar badge polling."""
    count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return JsonResponse({"unread_count": count})


def error_404(request, exception):
    return render(request, "404.html", status=404)


def error_403(request, exception):
    return render(request, "403.html", status=403)


def error_500(request):
    """FR-14.3: standalone template, no request context processors, no DB queries."""
    return HttpResponse(render_to_string("500.html"), status=500)
