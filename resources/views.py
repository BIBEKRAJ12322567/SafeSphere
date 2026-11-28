from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from config.choices import PUNJAB_DISTRICTS, HelpRequestStatus, ResourceType
from reports.models import HelpRequest

from .forms import ResourceForm, VolunteerProfileForm
from .models import Resource, VolunteerProfile


def _page(request, queryset):
    return Paginator(queryset, 10).get_page(request.GET.get("page"))


def _valid_choice(value, choices):
    return value if value in {key for key, _label in choices} else ""


# ---------------------------------------------------------------------------
# Public resource directory
# ---------------------------------------------------------------------------

def resource_list(request):
    """Public cards with GET search/type/district filters, 10 per page."""
    query = request.GET.get("q", "").strip()
    resource_type = _valid_choice(request.GET.get("type", ""), ResourceType.choices)
    district = _valid_choice(request.GET.get("district", ""), PUNJAB_DISTRICTS)
    preferred_district = request.session.get("preferred_district", "")
    if not district and preferred_district in {key for key, _label in PUNJAB_DISTRICTS}:
        district = preferred_district

    queryset = Resource.objects.all()
    if query:
        queryset = queryset.filter(
            Q(name__icontains=query)
            | Q(address__icontains=query)
            | Q(availability_notes__icontains=query)
        )
    if resource_type:
        queryset = queryset.filter(resource_type=resource_type)
    if district:
        queryset = queryset.filter(district=district)

    page_obj = _page(request, queryset.order_by("name", "-pk"))
    return render(
        request,
        "resources/resource_list.html",
        {
            "page_obj": page_obj,
            "resources": page_obj.object_list,
            "query": query,
            "type_filter": resource_type,
            "district_filter": district,
            "preferred_district": preferred_district,
            "type_choices": ResourceType.choices,
            "district_choices": PUNJAB_DISTRICTS,
        },
    )


def resource_detail(request, pk):
    """Public resource detail card with contact and availability information."""
    resource = get_object_or_404(Resource, pk=pk)
    return render(request, "resources/resource_detail.html", {"resource": resource})


# ---------------------------------------------------------------------------
# Admin-only resource CRUD
# ---------------------------------------------------------------------------

@login_required
@permission_required("resources.add_resource", raise_exception=True)
def resource_create(request):
    if request.method == "POST":
        form = ResourceForm(request.POST)
        if form.is_valid():
            resource = form.save()
            messages.success(request, f'Resource "{resource.name}" created.')
            return redirect("resources:resource_detail", pk=resource.pk)
    else:
        form = ResourceForm()
    return render(request, "resources/resource_form.html", {"form": form, "object": None})


@login_required
@permission_required("resources.change_resource", raise_exception=True)
def resource_update(request, pk):
    resource = get_object_or_404(Resource, pk=pk)
    if request.method == "POST":
        form = ResourceForm(request.POST, instance=resource)
        if form.is_valid():
            form.save()
            messages.success(request, "Resource updated.")
            return redirect("resources:resource_detail", pk=resource.pk)
    else:
        form = ResourceForm(instance=resource)
    return render(request, "resources/resource_form.html", {"form": form, "object": resource})


@login_required
@permission_required("resources.delete_resource", raise_exception=True)
def resource_delete(request, pk):
    """GET renders confirmation; only POST deletes."""
    resource = get_object_or_404(Resource, pk=pk)
    if request.method == "POST":
        name = resource.name
        resource.delete()
        messages.success(request, f'Resource "{name}" deleted.')
        return redirect("resources:resource_list")
    return render(request, "resources/resource_confirm_delete.html", {"resource": resource})


# ---------------------------------------------------------------------------
# Volunteer registration and read-only open requests
# ---------------------------------------------------------------------------

@login_required
def volunteer_register(request):
    """Volunteer group only; creates or updates the user's single profile."""
    if not request.user.groups.filter(name="Volunteer").exists():
        messages.error(request, "Only volunteers can register a volunteer profile.")
        return redirect("core:dashboard")

    profile = VolunteerProfile.objects.filter(user=request.user).first()
    if request.method == "POST":
        form = VolunteerProfileForm(request.POST, instance=profile)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.user = request.user
            saved.save()
            action = "updated" if profile else "created"
            messages.success(request, f"Volunteer profile {action}.")
            return redirect("resources:volunteer_register")
    else:
        form = VolunteerProfileForm(instance=profile)
    return render(
        request,
        "resources/volunteer_register.html",
        {"form": form, "profile": profile},
    )


@login_required
def volunteer_task_list(request):
    """Volunteers (and Admins) see open help requests; no assignment actions yet."""
    is_volunteer = request.user.groups.filter(name="Volunteer").exists()
    if not is_volunteer and not request.user.has_perm("reports.view_helprequest"):
        messages.error(request, "Only volunteers can view open help requests.")
        return redirect("core:dashboard")

    queryset = HelpRequest.objects.exclude(status=HelpRequestStatus.FULFILLED)
    page_obj = _page(request, queryset.order_by("-created_at", "-pk"))
    return render(
        request,
        "resources/volunteer_tasks.html",
        {"page_obj": page_obj, "requests": page_obj.object_list},
    )
