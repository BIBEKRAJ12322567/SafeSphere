import csv
from datetime import datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from config.choices import (
    DamageReportStatus,
    EmergencyReportStatus,
    HazardReportStatus,
    HelpCategory,
    HelpRequestStatus,
    Severity,
)

from .forms import (
    DamageReportForm,
    EmergencyReportForm,
    HazardReportForm,
    HelpRequestForm,
    SOSForm,
)
from .models import DamageReport, EmergencyReport, HazardReport, HelpRequest

REPORT_TRANSITIONS = {
    EmergencyReportStatus.PENDING: EmergencyReportStatus.UNDER_REVIEW,
    EmergencyReportStatus.UNDER_REVIEW: EmergencyReportStatus.RESPONDING,
    EmergencyReportStatus.RESPONDING: EmergencyReportStatus.RESOLVED,
}
HELP_TRANSITIONS = {
    HelpRequestStatus.PENDING: HelpRequestStatus.ASSIGNED,
    HelpRequestStatus.ASSIGNED: HelpRequestStatus.IN_PROGRESS,
    HelpRequestStatus.IN_PROGRESS: HelpRequestStatus.FULFILLED,
}
# Hazard verification can succeed or be rejected, but never go backwards.
HAZARD_TRANSITIONS = {
    HazardReportStatus.REPORTED: [HazardReportStatus.VERIFIED],
    HazardReportStatus.VERIFIED: [HazardReportStatus.FIXED, HazardReportStatus.REJECTED],
    HazardReportStatus.FIXED: [],
    HazardReportStatus.REJECTED: [],
}
DAMAGE_TRANSITIONS = {
    DamageReportStatus.SUBMITTED: DamageReportStatus.VERIFIED,
    DamageReportStatus.VERIFIED: DamageReportStatus.ASSESSED,
    DamageReportStatus.ASSESSED: DamageReportStatus.CLOSED,
    DamageReportStatus.CLOSED: None,
}


def _page(request, queryset):
    return Paginator(queryset, 10).get_page(request.GET.get("page"))


def _is_report_admin(user):
    """Admin authority comes from Django Group permissions, not Profile.role."""
    return user.has_perm("reports.view_emergencyreport")


def _is_help_admin(user):
    return user.has_perm("reports.view_helprequest")


# ---------------------------------------------------------------------------
# Emergency reports and SOS
# ---------------------------------------------------------------------------

@login_required
def report_list(request):
    """Own reports for citizens; all reports (SOS first) for Admin, filterable."""
    is_admin = _is_report_admin(request.user)
    queryset = EmergencyReport.objects.select_related("reporter", "disaster")
    if not is_admin:
        queryset = queryset.filter(reporter=request.user)

    status = request.GET.get("status", "")
    if status in {value for value, _label in EmergencyReportStatus.choices}:
        queryset = queryset.filter(status=status)
    else:
        status = ""

    ordering = ["-is_sos", "-created_at", "-pk"] if is_admin else ["-created_at", "-pk"]
    page_obj = _page(request, queryset.order_by(*ordering))
    return render(
        request,
        "reports/report_list.html",
        {
            "page_obj": page_obj,
            "reports": page_obj.object_list,
            "is_admin": is_admin,
            "status_filter": status,
            "status_choices": EmergencyReportStatus.choices,
        },
    )


@login_required
def report_detail(request, pk):
    """Owner or Admin only. Other users get 404, never a permission hint."""
    report = get_object_or_404(EmergencyReport.objects.select_related("reporter"), pk=pk)
    if not _is_report_admin(request.user) and report.reporter_id != request.user.pk:
        raise Http404("No report matches this id for this user.")
    return render(
        request,
        "reports/report_detail.html",
        {
            "report": report,
            "is_admin": _is_report_admin(request.user),
            "next_status": REPORT_TRANSITIONS.get(report.status),
        },
    )


@login_required
def report_create(request):
    """Full report form with server-side phone/photo validation, then PRG."""
    if request.method == "POST":
        form = EmergencyReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.save()
            messages.success(request, f"Report submitted. Reference #{report.pk}.")
            return redirect("reports:report_detail", pk=report.pk)
    else:
        form = EmergencyReportForm()
    return render(request, "reports/report_form.html", {"form": form})


@login_required
def sos_create(request):
    """Short SOS form: forces is_sos=True, severity Critical, status Pending."""
    if request.method == "POST":
        form = SOSForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            report = EmergencyReport.objects.create(
                reporter=request.user,
                title=f"SOS - {data['location']}"[:150],
                disaster_type=data["disaster_type"],
                district=data["district"],
                location=data["location"],
                description=data["description"] or "SOS",
                severity=Severity.CRITICAL,
                contact_phone=data["contact_phone"],
                latitude=data.get("latitude"),
                longitude=data.get("longitude"),
                is_sos=True,
                status=EmergencyReportStatus.PENDING,
            )
            messages.success(request, f"SOS raised. Reference #{report.pk}.")
            return redirect("reports:report_detail", pk=report.pk)
    else:
        form = SOSForm()
    return render(request, "reports/sos_form.html", {"form": form})


@login_required
@permission_required("reports.change_emergencyreport", raise_exception=True)
@require_POST
def report_status(request, pk):
    """Admin-only POST status change; only the next forward step is allowed."""
    report = get_object_or_404(EmergencyReport, pk=pk)
    target = request.POST.get("status", "")
    allowed = REPORT_TRANSITIONS.get(report.status)
    if target != allowed:
        messages.error(request, "That status change is not allowed.")
    else:
        report.status = target
        report.save(update_fields=["status", "updated_at"])
        from django.urls import reverse
        from core.models import notify_user

        notify_user(
            report.reporter,
            f"Emergency Report #{report.pk} updated",
            f"Status changed to {report.get_status_display()}.",
            link=reverse("reports:report_detail", kwargs={"pk": report.pk}),
            level="info",
        )
        messages.success(request, f"Report marked {report.get_status_display()}.")
    return redirect("reports:report_detail", pk=report.pk)


# ---------------------------------------------------------------------------
# Help requests
# ---------------------------------------------------------------------------

@login_required
def help_list(request):
    """Own requests for citizens; Admin gets filters by type, status, date and people."""
    is_admin = _is_help_admin(request.user)
    queryset = HelpRequest.objects.all()
    if not is_admin:
        queryset = queryset.filter(requester=request.user)

    category = request.GET.get("category", "")
    if category in {value for value, _label in HelpCategory.choices}:
        queryset = queryset.filter(category=category)
    else:
        category = ""

    status = request.GET.get("status", "")
    if status in {value for value, _label in HelpRequestStatus.choices}:
        queryset = queryset.filter(status=status)
    else:
        status = ""

    date = request.GET.get("date", "")
    if date:
        try:
            chosen = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            date = ""
        else:
            start = timezone.make_aware(datetime.combine(chosen, time.min))
            queryset = queryset.filter(
                created_at__gte=start, created_at__lt=start + timedelta(days=1)
            )

    min_people = request.GET.get("min_people", "")
    if min_people.isdigit():
        queryset = queryset.filter(people_affected__gte=int(min_people))
    else:
        min_people = ""

    page_obj = _page(request, queryset.order_by("-created_at", "-pk"))
    return render(
        request,
        "reports/help_list.html",
        {
            "page_obj": page_obj,
            "requests": page_obj.object_list,
            "is_admin": is_admin,
            "category_filter": category,
            "status_filter": status,
            "date_filter": date,
            "min_people": min_people,
            "category_choices": HelpCategory.choices,
            "status_choices": HelpRequestStatus.choices,
        },
    )


@login_required
def help_detail(request, pk):
    """Owner or Admin only; other users get 404."""
    help_request = get_object_or_404(HelpRequest.objects.select_related("requester"), pk=pk)
    if not _is_help_admin(request.user) and help_request.requester_id != request.user.pk:
        raise Http404("No help request matches this id for this user.")
    return render(
        request,
        "reports/help_detail.html",
        {
            "help_request": help_request,
            "is_admin": _is_help_admin(request.user),
            "next_status": HELP_TRANSITIONS.get(help_request.status),
        },
    )


@login_required
def help_create(request):
    """Create a help request for the signed-in user, then PRG with a message."""
    if request.method == "POST":
        form = HelpRequestForm(request.POST)
        if form.is_valid():
            help_request = form.save(commit=False)
            help_request.requester = request.user
            help_request.save()
            messages.success(request, f"Help request submitted. Reference #{help_request.pk}.")
            return redirect("reports:help_detail", pk=help_request.pk)
    else:
        form = HelpRequestForm()
    return render(request, "reports/help_form.html", {"form": form})


@login_required
@permission_required("reports.change_helprequest", raise_exception=True)
@require_POST
def help_status(request, pk):
    """Admin-only POST status change; only the next forward step is allowed."""
    help_request = get_object_or_404(HelpRequest, pk=pk)
    target = request.POST.get("status", "")
    allowed = HELP_TRANSITIONS.get(help_request.status)
    if target != allowed:
        messages.error(request, "That status change is not allowed.")
    else:
        help_request.status = target
        help_request.save(update_fields=["status", "updated_at"])
        from django.urls import reverse
        from core.models import notify_user

        notify_user(
            help_request.requester,
            f"Help Request #{help_request.pk} updated",
            f"Status changed to {help_request.get_status_display()}.",
            link=reverse("reports:help_detail", kwargs={"pk": help_request.pk}),
            level="success" if target == HelpRequestStatus.FULFILLED else "info",
        )
        messages.success(request, f"Request marked {help_request.get_status_display()}.")
    return redirect("reports:help_detail", pk=help_request.pk)


# ---------------------------------------------------------------------------
# Should-tier hazard and damage reports
# ---------------------------------------------------------------------------

@login_required
def hazard_list(request):
    """Own hazards for citizens; Admin sees all with a GET status filter."""
    is_admin = request.user.has_perm("reports.view_hazardreport")
    queryset = HazardReport.objects.select_related("reporter")
    if not is_admin:
        queryset = queryset.filter(reporter=request.user)

    status = request.GET.get("status", "")
    if status in {value for value, _label in HazardReportStatus.choices}:
        queryset = queryset.filter(status=status)
    else:
        status = ""

    page_obj = _page(request, queryset.order_by("-created_at", "-pk"))
    return render(
        request,
        "reports/hazard_list.html",
        {
            "page_obj": page_obj,
            "hazards": page_obj.object_list,
            "is_admin": is_admin,
            "status_filter": status,
            "status_choices": HazardReportStatus.choices,
        },
    )


@login_required
def hazard_detail(request, pk):
    """Owner or Admin only; other users get 404."""
    hazard = get_object_or_404(HazardReport.objects.select_related("reporter"), pk=pk)
    is_admin = request.user.has_perm("reports.view_hazardreport")
    if not is_admin and hazard.reporter_id != request.user.pk:
        raise Http404("No hazard report matches this id for this user.")
    allowed = HAZARD_TRANSITIONS.get(hazard.status, [])
    return render(
        request,
        "reports/hazard_detail.html",
        {"hazard": hazard, "is_admin": is_admin, "next_statuses": allowed},
    )


@login_required
def hazard_create(request):
    """Signed-in users submit a hazard with server-side photo validation."""
    if request.method == "POST":
        form = HazardReportForm(request.POST, request.FILES)
        if form.is_valid():
            hazard = form.save(commit=False)
            hazard.reporter = request.user
            hazard.save()
            messages.success(request, f"Hazard report submitted. Reference #{hazard.pk}.")
            return redirect("reports:hazard_detail", pk=hazard.pk)
    else:
        form = HazardReportForm()
    return render(request, "reports/hazard_form.html", {"form": form})


@login_required
@permission_required("reports.change_hazardreport", raise_exception=True)
@require_POST
def hazard_status(request, pk):
    """Admin-only POST status change; reported→verified→fixed/rejected only."""
    hazard = get_object_or_404(HazardReport, pk=pk)
    target = request.POST.get("status", "")
    if target not in HAZARD_TRANSITIONS.get(hazard.status, []):
        messages.error(request, "That hazard status change is not allowed.")
    else:
        hazard.status = target
        hazard.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Hazard marked {hazard.get_status_display()}.")
    return redirect("reports:hazard_detail", pk=hazard.pk)


@login_required
def damage_list(request):
    """Own damage reports for citizens; Admin sees all with a GET status filter."""
    is_admin = request.user.has_perm("reports.view_damagereport")
    queryset = DamageReport.objects.select_related("reporter")
    if not is_admin:
        queryset = queryset.filter(reporter=request.user)

    status = request.GET.get("status", "")
    if status in {value for value, _label in DamageReportStatus.choices}:
        queryset = queryset.filter(status=status)
    else:
        status = ""

    page_obj = _page(request, queryset.order_by("-created_at", "-pk"))
    return render(
        request,
        "reports/damage_list.html",
        {
            "page_obj": page_obj,
            "damages": page_obj.object_list,
            "is_admin": is_admin,
            "status_filter": status,
            "status_choices": DamageReportStatus.choices,
        },
    )


@login_required
def damage_detail(request, pk):
    """Owner or Admin only; other users get 404."""
    damage = get_object_or_404(DamageReport.objects.select_related("reporter"), pk=pk)
    is_admin = request.user.has_perm("reports.view_damagereport")
    if not is_admin and damage.reporter_id != request.user.pk:
        raise Http404("No damage report matches this id for this user.")
    next_status = DAMAGE_TRANSITIONS.get(damage.status)
    return render(
        request,
        "reports/damage_detail.html",
        {"damage": damage, "is_admin": is_admin, "next_status": next_status},
    )


@login_required
def damage_create(request):
    """Signed-in users submit damage with an optional validated photo."""
    if request.method == "POST":
        form = DamageReportForm(request.POST, request.FILES)
        if form.is_valid():
            damage = form.save(commit=False)
            damage.reporter = request.user
            damage.save()
            messages.success(request, f"Damage report submitted. Reference #{damage.pk}.")
            return redirect("reports:damage_detail", pk=damage.pk)
    else:
        form = DamageReportForm()
    return render(request, "reports/damage_form.html", {"form": form})


@login_required
@permission_required("reports.change_damagereport", raise_exception=True)
@require_POST
def damage_status(request, pk):
    """Admin-only POST status change: submitted→verified→assessed→closed."""
    damage = get_object_or_404(DamageReport, pk=pk)
    target = request.POST.get("status", "")
    allowed = DAMAGE_TRANSITIONS.get(damage.status)
    if target != allowed:
        messages.error(request, "That damage status change is not allowed.")
    else:
        damage.status = target
        damage.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Damage report marked {damage.get_status_display()}.")
    return redirect("reports:damage_detail", pk=damage.pk)


# ---------------------------------------------------------------------------
# Protected report photos (NFR-S4)
# ---------------------------------------------------------------------------

_KIND_MODELS = {
    "emergency": (EmergencyReport, "reports:report_detail"),
    "hazard": (HazardReport, "reports:hazard_detail"),
    "damage": (DamageReport, "reports:damage_detail"),
}


@login_required
def report_photo(request, kind, pk):
    """Serve a report photo only to the owner or a user with the matching view permission.

    URL: /reports/photo/<kind>/<pk>/
    - kind must be exactly "emergency", "hazard", or "damage" (else 404)
    - Anonymous users → login redirect
    - Owner or matching perm → FileResponse
    - Everyone else → 404
    """
    kind = kind.lower()
    model_cls, detail_name = _KIND_MODELS.get(kind, (None, None))
    if model_cls is None:
        raise Http404("No report matches this type.")

    report = get_object_or_404(model_cls, pk=pk)

    # Owner access
    if report.reporter_id == request.user.pk:
        pass  # allow
    # Admin with matching view permission
    elif request.user.has_perm(f"reports.view_{model_cls._meta.model_name}"):
        pass  # allow
    else:
        raise Http404("No report matches this type for this user.")

    # Stream the photo file
    try:
        return FileResponse(open(report.photo.path, "rb"))
    except (FileNotFoundError, ValueError):
        raise Http404("Report photo not found.")


@login_required
@permission_required("reports.view_emergencyreport", raise_exception=True)
def report_export_csv(request):
    """Admin-only CSV export of emergency reports (SOS first)."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="emergency_reports.csv"'
    writer = csv.writer(response)
    writer.writerow(
        [
            "ID",
            "SOS",
            "Title",
            "Disaster Type",
            "Severity",
            "Status",
            "District",
            "Location",
            "Reporter",
            "Phone",
            "Created At",
        ]
    )
    for r in EmergencyReport.objects.select_related("reporter").order_by("-is_sos", "-created_at"):
        writer.writerow(
            [
                r.pk,
                "YES" if r.is_sos else "NO",
                r.title,
                r.get_disaster_type_display(),
                r.get_severity_display(),
                r.get_status_display(),
                r.get_district_display() if r.district else "",
                r.location,
                r.reporter.username,
                r.contact_phone,
                r.created_at.strftime("%Y-%m-%d %H:%M"),
            ]
        )
    return response


@login_required
@permission_required("reports.view_helprequest", raise_exception=True)
def help_export_csv(request):
    """Admin-only CSV export of help requests."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="help_requests.csv"'
    writer = csv.writer(response)
    writer.writerow(
        [
            "ID",
            "Category",
            "Severity",
            "Status",
            "District",
            "Location",
            "People Affected",
            "Requester",
            "Phone",
            "Created At",
        ]
    )
    for h in HelpRequest.objects.select_related("requester").order_by("-created_at"):
        writer.writerow(
            [
                h.pk,
                h.get_category_display(),
                h.get_severity_display(),
                h.get_status_display(),
                h.get_district_display() if h.district else "",
                h.location,
                h.people_affected,
                h.requester.username,
                h.contact_phone,
                h.created_at.strftime("%Y-%m-%d %H:%M"),
            ]
        )
    return response
