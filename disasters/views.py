from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from config.choices import (
    AlertStatus,
    CheckInStatus,
    ContactCategory,
    DisasterStatus,
    DisasterType,
    PUNJAB_DISTRICTS,
)

from .forms import (
    AlertForm,
    CheckInForm,
    DisasterForm,
    EmergencyContactForm,
    MissingPersonForm,
    RecoveryUpdateForm,
)
from .models import (
    Alert,
    ChecklistItem,
    Disaster,
    EmergencyContact,
    MissingPerson,
    RecoveryUpdate,
    SafetyCheckIn,
    SafetyGuide,
    UserChecklistProgress,
)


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
            if alert.severity in ("critical", "high"):
                from django.contrib.auth import get_user_model
                from django.urls import reverse
                from core.models import Notification

                User = get_user_model()
                recipients = User.objects.filter(is_active=True)
                if alert.district:
                    district_users = recipients.filter(profile__district=alert.district)
                    if district_users.exists():
                        recipients = district_users
                detail_url = reverse("disasters:alert_detail", kwargs={"pk": alert.pk})
                Notification.objects.bulk_create(
                    [
                        Notification(
                            recipient=u,
                            title=f"{alert.get_severity_display()} Alert: {alert.title}"[:150],
                            message=alert.message[:300],
                            link=detail_url,
                            level="danger" if alert.severity == "critical" else "warning",
                        )
                        for u in recipients
                    ]
                )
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


# ---------------------------------------------------------------------------
# Should-tier features
# ---------------------------------------------------------------------------

@login_required
def checklist(request):
    """Tick/untick active checklist items; progress is per user with unique rows."""
    items = list(ChecklistItem.objects.filter(is_active=True).select_related("guide"))
    completed_ids = set(
        UserChecklistProgress.objects.filter(user=request.user).values_list("item_id", flat=True)
    )

    if request.method == "POST":
        raw_id = request.POST.get("item_id", "")
        if raw_id.isdigit():
            item = ChecklistItem.objects.filter(pk=int(raw_id), is_active=True).first()
            if item is not None:
                progress = UserChecklistProgress.objects.filter(
                    user=request.user, item=item
                ).first()
                if progress:
                    progress.delete()
                    messages.success(request, f'"{item.title}" marked not done.')
                else:
                    UserChecklistProgress.objects.create(user=request.user, item=item)
                    messages.success(request, f'"{item.title}" marked done.')
        return redirect("disasters:checklist")

    grouped = {}
    for item in items:
        grouped.setdefault(item.guide, []).append(item)
    done = len(completed_ids.intersection({item.pk for item in items}))
    total = len(items)
    percent = round(done * 100 / total) if total else 0
    return render(
        request,
        "disasters/checklist.html",
        {
            "groups": list(grouped.items()),
            "completed_ids": completed_ids,
            "done": done,
            "total": total,
            "percent": percent,
        },
    )


@login_required
def contact_list(request):
    """All signed-in users see the directory grouped by emergency category."""
    contacts = EmergencyContact.objects.select_related("user")
    grouped = {value: [] for value, _label in ContactCategory.choices}
    for contact in contacts:
        grouped.setdefault(contact.category, []).append(contact)
    contact_groups = [
        (value, label, grouped.get(value, [])) for value, label in ContactCategory.choices
    ]
    return render(
        request,
        "disasters/contact_list.html",
        {
            "contact_groups": contact_groups,
            "can_edit": request.user.has_perm("disasters.change_emergencycontact"),
        },
    )


@login_required
@permission_required("disasters.add_emergencycontact", raise_exception=True)
def contact_create(request):
    if request.method == "POST":
        form = EmergencyContactForm(request.POST)
        if form.is_valid():
            contact = form.save()
            messages.success(request, f'Contact "{contact.name}" created.')
            return redirect("disasters:contact_list")
    else:
        form = EmergencyContactForm()
    return render(request, "disasters/contact_form.html", {"form": form, "object": None})


@login_required
@permission_required("disasters.change_emergencycontact", raise_exception=True)
def contact_update(request, pk):
    contact = get_object_or_404(EmergencyContact, pk=pk)
    if request.method == "POST":
        form = EmergencyContactForm(request.POST, instance=contact)
        if form.is_valid():
            form.save()
            messages.success(request, "Contact updated.")
            return redirect("disasters:contact_list")
    else:
        form = EmergencyContactForm(instance=contact)
    return render(request, "disasters/contact_form.html", {"form": form, "object": contact})


@login_required
@permission_required("disasters.delete_emergencycontact", raise_exception=True)
def contact_delete(request, pk):
    contact = get_object_or_404(EmergencyContact, pk=pk)
    if request.method == "POST":
        name = contact.name
        contact.delete()
        messages.success(request, f'Contact "{name}" deleted.')
        return redirect("disasters:contact_list")
    return render(
        request, "disasters/contact_confirm_delete.html", {"contact": contact}
    )


@login_required
def check_in(request):
    """Safe / Need Help check-in; one row per user per active disaster."""
    active_disasters = Disaster.objects.filter(status=DisasterStatus.ACTIVE)
    if not active_disasters.exists():
        return render(
            request,
            "disasters/check_in.html",
            {"active_disasters": [], "unavailable": True, "counts": []},
        )

    if request.method == "POST":
        form = CheckInForm(request.POST, active_disasters=active_disasters)
        if form.is_valid():
            data = form.cleaned_data
            checkin, _created = SafetyCheckIn.objects.update_or_create(
                user=request.user,
                disaster=data["disaster"],
                defaults={"status": data["status"], "note": data["note"]},
            )
            messages.success(
                request, f'Check-in saved: {checkin.get_status_display()} for {checkin.disaster.name}.'
            )
            return redirect("disasters:check_in")
    else:
        form = CheckInForm(active_disasters=active_disasters)

    counts = (
        SafetyCheckIn.objects.values("disaster__name")
        .annotate(
            safe=Count("id", filter=Q(status=CheckInStatus.SAFE)),
            need_help=Count("id", filter=Q(status=CheckInStatus.NEED_HELP)),
        )
        .order_by("disaster__name")
    )
    return render(
        request,
        "disasters/check_in.html",
        {
            "form": form,
            "active_disasters": active_disasters,
            "unavailable": False,
            "counts": counts,
            "is_admin": request.user.has_perm("disasters.view_safetycheckin"),
        },
    )


def recovery_list(request):
    """Public, newest-first list of published recovery updates."""
    page_obj = _page(request, RecoveryUpdate.objects.select_related("disaster"), 10)
    return render(
        request,
        "disasters/recovery_list.html",
        {"page_obj": page_obj, "updates": page_obj.object_list},
    )


@login_required
@permission_required("disasters.add_recoveryupdate", raise_exception=True)
def recovery_create(request):
    if request.method == "POST":
        form = RecoveryUpdateForm(request.POST)
        if form.is_valid():
            update = form.save()
            messages.success(request, f'Recovery update "{update.title}" published.')
            return redirect("disasters:recovery_list")
    else:
        form = RecoveryUpdateForm()
    return render(request, "disasters/recovery_form.html", {"form": form, "object": None})


@login_required
@permission_required("disasters.change_recoveryupdate", raise_exception=True)
def recovery_update(request, pk):
    update = get_object_or_404(RecoveryUpdate, pk=pk)
    if request.method == "POST":
        form = RecoveryUpdateForm(request.POST, instance=update)
        if form.is_valid():
            form.save()
            messages.success(request, "Recovery update updated.")
            return redirect("disasters:recovery_list")
    else:
        form = RecoveryUpdateForm(instance=update)
    return render(request, "disasters/recovery_form.html", {"form": form, "object": update})


@login_required
@permission_required("disasters.delete_recoveryupdate", raise_exception=True)
def recovery_delete(request, pk):
    update = get_object_or_404(RecoveryUpdate, pk=pk)
    if request.method == "POST":
        title = update.title
        update.delete()
        messages.success(request, f'Recovery update "{title}" deleted.')
        return redirect("disasters:recovery_list")
    return render(request, "disasters/recovery_confirm_delete.html", {"update": update})


def person_finder(request):
    """Search privacy-safe 'I'm Safe' check-ins and active missing person notices."""
    query = request.GET.get("q", "").strip()
    raw_district = request.GET.get("district", "")
    district = raw_district if raw_district in {k for k, _ in PUNJAB_DISTRICTS} else ""

    checkins = []
    if query or district:
        qs = SafetyCheckIn.objects.select_related("user", "user__profile", "disaster")
        if query:
            qs = qs.filter(
                Q(user__username__icontains=query)
                | Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
            )
        if district:
            qs = qs.filter(user__profile__district=district)
        checkins = qs[:20]

    missing_qs = MissingPerson.objects.select_related("reporter", "disaster")
    if query:
        missing_qs = missing_qs.filter(
            Q(full_name__icontains=query) | Q(last_seen_location__icontains=query)
        )
    if district:
        missing_qs = missing_qs.filter(district=district)

    page_obj = _page(request, missing_qs, 10)
    return render(
        request,
        "disasters/person_finder.html",
        {
            "query": query,
            "district_filter": district,
            "district_choices": PUNJAB_DISTRICTS,
            "checkins": checkins,
            "page_obj": page_obj,
            "missing_persons": page_obj.object_list,
        },
    )


@login_required
def missing_person_create(request):
    """Post a missing person notice during a disaster."""
    if request.method == "POST":
        form = MissingPersonForm(request.POST)
        if form.is_valid():
            notice = form.save(commit=False)
            notice.reporter = request.user
            notice.save()
            messages.success(request, f'Missing person notice posted for "{notice.full_name}".')
            return redirect("disasters:person_finder")
    else:
        form = MissingPersonForm()
    return render(request, "disasters/missing_person_form.html", {"form": form})


@login_required
@require_POST
def missing_person_found(request, pk):
    """Allow the reporter or an admin to mark a missing person as found."""
    notice = get_object_or_404(MissingPerson, pk=pk)
    if notice.reporter_id != request.user.pk and not request.user.has_perm("disasters.change_disaster"):
        messages.error(request, "You do not have permission to update this notice.")
        return redirect("disasters:person_finder")
    notice.is_found = True
    notice.save(update_fields=["is_found", "updated_at"])
    messages.success(request, f'Marked "{notice.full_name}" as Found.')
    return redirect("disasters:person_finder")
