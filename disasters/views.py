from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from config.choices import AlertStatus, DisasterType, PUNJAB_DISTRICTS

from .forms import AlertForm, DisasterForm
from .models import Alert, Disaster, SafetyGuide


def _page(request, queryset, per_page):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


# ---------------------------------------------------------------------------
# Public pages
# ---------------------------------------------------------------------------

def disaster_list(request):
    """Public paginated list of disasters."""
    page_obj = _page(request, Disaster.objects.all(), 10)
    return render(
        request,
        "disasters/disaster_list.html",
        {"page_obj": page_obj, "disasters": page_obj.object_list},
    )


def disaster_detail(request, pk):
    """Public disaster detail. Unknown ids render the custom 404 page."""
    disaster = get_object_or_404(Disaster, pk=pk)
    return render(request, "disasters/disaster_detail.html", {"disaster": disaster})


def alert_list(request):
    """Public alert history, filtered by status/type via GET, 10 per page."""
    status = request.GET.get("status", AlertStatus.ACTIVE)
    if status not in {value for value, _label in AlertStatus.choices} | {"all"}:
        status = AlertStatus.ACTIVE

    disaster_type = request.GET.get("disaster_type", "")
    if disaster_type not in {value for value, _label in DisasterType.choices}:
        disaster_type = ""

    district = request.GET.get("district", "")
    if district not in {value for value, _label in PUNJAB_DISTRICTS}:
        district = ""
    if not district:
        preferred = request.session.get("preferred_district", "")
        if preferred in {value for value, _label in PUNJAB_DISTRICTS}:
            district = preferred

    queryset = Alert.objects.select_related("disaster").order_by("-created_at", "-pk")
    if status != "all":
        queryset = queryset.filter(status=status)
    if disaster_type:
        queryset = queryset.filter(disaster__disaster_type=disaster_type)
    if district:
        queryset = queryset.filter(disaster__district=district)

    page_obj = _page(request, queryset, 10)
    return render(
        request,
        "disasters/alert_list.html",
        {
            "page_obj": page_obj,
            "alerts": page_obj.object_list,
            "status_filter": status,
            "type_filter": disaster_type,
            "status_choices": AlertStatus.choices,
            "type_choices": DisasterType.choices,
            "district_filter": district,
            "district_choices": PUNJAB_DISTRICTS,
        },
    )


def alert_detail(request, pk):
    """Public alert detail. Unknown ids render the custom 404 page."""
    alert = get_object_or_404(Alert.objects.select_related("disaster"), pk=pk)
    return render(request, "disasters/alert_detail.html", {"alert": alert})


def guide_list(request):
    """Public guide list with GET search and disaster-type filter, 10 per page."""
    query = request.GET.get("q", "").strip()
    guide_type = request.GET.get("type", "")
    if guide_type not in {value for value, _label in DisasterType.choices}:
        guide_type = ""

    queryset = SafetyGuide.objects.all()
    if query:
        queryset = queryset.filter(Q(title__icontains=query) | Q(content__icontains=query))
    if guide_type:
        queryset = queryset.filter(disaster_type=guide_type)

    page_obj = _page(request, queryset, 10)
    return render(
        request,
        "disasters/guide_list.html",
        {
            "page_obj": page_obj,
            "guides": page_obj.object_list,
            "query": query,
            "type_filter": guide_type,
            "type_choices": DisasterType.choices,
        },
    )


def guide_detail(request, slug):
    """Public guide detail by unique slug. Unknown slugs render custom 404."""
    guide = get_object_or_404(SafetyGuide, slug=slug)
    return render(request, "disasters/guide_detail.html", {"guide": guide})


@require_POST
def alert_dismiss(request):
    """Hide a critical alert for this session only, then PRG back to safety."""
    dismissed = request.session.get("dismissed_alert_ids", [])
    changed = False
    for raw_id in request.POST.getlist("alert_id"):
        if not raw_id.isdigit():
            continue
        alert_id = int(raw_id)
        if alert_id not in dismissed:
            dismissed.append(alert_id)
            changed = True
    if changed:
        request.session["dismissed_alert_ids"] = dismissed
        messages.success(request, "Alert dismissed for this session.")

    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("core:home")
    return redirect(next_url)


@require_POST
def preferred_location(request):
    """Store/clear a preferred Punjab district in the session, then PRG."""
    district = request.POST.get("district", "")
    valid = {value for value, _label in PUNJAB_DISTRICTS}
    if request.POST.get("clear"):
        request.session.pop("preferred_district", None)
        messages.success(request, "Preferred location cleared.")
    elif district in valid:
        request.session["preferred_district"] = district
        label = dict(PUNJAB_DISTRICTS)[district]
        messages.success(request, f"Preferred location set to {label}.")
    # Anything else is silently ignored; only a valid district or clear=1
    # may change the session value.

    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("resources:resource_list")
    return redirect(next_url)


# ---------------------------------------------------------------------------
# Admin-only CRUD (permission checks, never Profile.role)
# ---------------------------------------------------------------------------

@login_required
@permission_required("disasters.add_disaster", raise_exception=True)
def disaster_create(request):
    if request.method == "POST":
        form = DisasterForm(request.POST)
        if form.is_valid():
            disaster = form.save()
            messages.success(request, f'Disaster "{disaster.name}" created.')
            return redirect("disasters:disaster_detail", pk=disaster.pk)
    else:
        form = DisasterForm()
    return render(request, "disasters/disaster_form.html", {"form": form, "object": None})


@login_required
@permission_required("disasters.change_disaster", raise_exception=True)
def disaster_update(request, pk):
    disaster = get_object_or_404(Disaster, pk=pk)
    if request.method == "POST":
        form = DisasterForm(request.POST, instance=disaster)
        if form.is_valid():
            form.save()
            messages.success(request, "Disaster updated.")
            return redirect("disasters:disaster_detail", pk=disaster.pk)
    else:
        form = DisasterForm(instance=disaster)
    return render(
        request, "disasters/disaster_form.html", {"form": form, "object": disaster}
    )


@login_required
@permission_required("disasters.delete_disaster", raise_exception=True)
def disaster_delete(request, pk):
    """GET asks for confirmation; only POST actually deletes."""
    disaster = get_object_or_404(Disaster, pk=pk)
    if request.method == "POST":
        name = disaster.name
        disaster.delete()
        messages.success(request, f'Disaster "{name}" deleted.')
        return redirect("disasters:disaster_list")
    return render(request, "disasters/disaster_confirm_delete.html", {"disaster": disaster})


@login_required
@permission_required("disasters.add_alert", raise_exception=True)
def alert_create(request):
    if request.method == "POST":
        form = AlertForm(request.POST)
        if form.is_valid():
            alert = form.save()
            messages.success(request, f'Alert "{alert.title}" created.')
            return redirect("disasters:alert_detail", pk=alert.pk)
    else:
        form = AlertForm()
    return render(request, "disasters/alert_form.html", {"form": form, "object": None})


@login_required
@permission_required("disasters.change_alert", raise_exception=True)
def alert_update(request, pk):
    alert = get_object_or_404(Alert, pk=pk)
    if request.method == "POST":
        form = AlertForm(request.POST, instance=alert)
        if form.is_valid():
            form.save()
            messages.success(request, "Alert updated.")
            return redirect("disasters:alert_detail", pk=alert.pk)
    else:
        form = AlertForm(instance=alert)
    return render(request, "disasters/alert_form.html", {"form": form, "object": alert})


@login_required
@permission_required("disasters.delete_alert", raise_exception=True)
def alert_delete(request, pk):
    """GET asks for confirmation; only POST actually deletes."""
    alert = get_object_or_404(Alert, pk=pk)
    if request.method == "POST":
        title = alert.title
        alert.delete()
        messages.success(request, f'Alert "{title}" deleted.')
        return redirect("disasters:alert_list")
    return render(request, "disasters/alert_confirm_delete.html", {"alert": alert})
