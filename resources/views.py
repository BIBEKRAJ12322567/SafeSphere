from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from config.choices import (
    PUNJAB_DISTRICTS,
    HelpRequestStatus,
    ResourceType,
    VolunteerTaskStatus,
)
from reports.models import HelpRequest

from .forms import ResourceForm, TaskAssignForm, VolunteerProfileForm
from .models import Resource, VolunteerProfile, VolunteerTask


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
    can_adjust_occupancy = request.user.is_authenticated and (
        request.user.has_perm("resources.change_resource")
        or request.user.groups.filter(name="Volunteer").exists()
    )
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
            "can_adjust_occupancy": can_adjust_occupancy,
        },
    )


def resource_detail(request, pk):
    """Public resource detail card with contact and availability information."""
    resource = get_object_or_404(Resource, pk=pk)
    can_adjust_occupancy = request.user.is_authenticated and (
        request.user.has_perm("resources.change_resource")
        or request.user.groups.filter(name="Volunteer").exists()
    )
    return render(
        request,
        "resources/resource_detail.html",
        {"resource": resource, "can_adjust_occupancy": can_adjust_occupancy},
    )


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


@login_required
@require_POST
def resource_adjust_occupancy(request, pk):
    """Allow Admin or Volunteer to increment/decrement shelter occupancy (+1 / -1)."""
    is_allowed = (
        request.user.has_perm("resources.change_resource")
        or request.user.groups.filter(name="Volunteer").exists()
    )
    if not is_allowed:
        raise Http404("Not authorized.")
    resource = get_object_or_404(Resource, pk=pk)
    action = request.POST.get("action")
    if action == "inc":
        if resource.capacity is None or resource.occupied_capacity < resource.capacity:
            resource.occupied_capacity += 1
    elif action == "dec":
        if resource.occupied_capacity > 0:
            resource.occupied_capacity -= 1
    resource.sync_availability_from_capacity()
    resource.save(update_fields=["occupied_capacity", "availability_status", "updated_at"])
    messages.success(
        request,
        f'Updated occupancy for "{resource.name}" ({resource.occupied_capacity}/{resource.capacity or "∞"}).',
    )
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        return redirect(next_url)
    return redirect("resources:resource_detail", pk=resource.pk)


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


@login_required
@permission_required("resources.add_volunteertask", raise_exception=True)
def task_assign(request):
    """Admin assigns one or more volunteers to a single open help request."""
    if request.method == "POST":
        form = TaskAssignForm(request.POST)
        if form.is_valid():
            help_request = form.cleaned_data["help_request"]
            created, duplicates = 0, 0
            for volunteer in form.cleaned_data["volunteers"]:
                task, was_created = VolunteerTask.objects.get_or_create(
                    volunteer=volunteer,
                    help_request=help_request,
                    defaults={"assigned_by": request.user},
                )
                if was_created:
                    created += 1
                    from django.urls import reverse
                    from core.models import notify_user

                    notify_user(
                        volunteer.user,
                        f"New Volunteer Task Assigned (#{help_request.pk})",
                        f"{help_request.get_category_display()} at {help_request.location}.",
                        link=reverse("resources:task_list_my"),
                        level="warning",
                    )
                else:
                    duplicates += 1
            if created:
                messages.success(request, f"Assigned {created} volunteer(s) to request #{help_request.pk}.")
            if duplicates:
                messages.info(request, f"{duplicates} volunteer(s) were already assigned to this request.")
            return redirect("reports:help_detail", pk=help_request.pk)
    else:
        form = TaskAssignForm()
    return render(request, "resources/task_assign.html", {"form": form})


@login_required
def task_list_my(request):
    """A volunteer sees only their own tasks, including request contact details."""
    profile = VolunteerProfile.objects.filter(user=request.user).first()
    if profile is None:
        messages.error(request, "Register a volunteer profile first.")
        return redirect("resources:volunteer_register")

    page_obj = _page(
        request,
        VolunteerTask.objects.filter(volunteer=profile).select_related(
            "help_request", "help_request__requester"
        ),
    )
    return render(
        request,
        "resources/task_list_my.html",
        {"page_obj": page_obj, "tasks": page_obj.object_list},
    )


def _own_task_or_404(request, pk):
    """Ownership check returns 404 so other users cannot learn task ids."""
    task = get_object_or_404(
        VolunteerTask.objects.select_related("volunteer", "help_request"), pk=pk
    )
    if task.volunteer.user_id != request.user.pk:
        raise Http404("No task matches this id for this user.")
    return task


@login_required
@require_POST
def task_accept(request, pk):
    """Assigned volunteer accepts their own task: assigned → accepted only."""
    task = _own_task_or_404(request, pk)
    if task.status != VolunteerTaskStatus.ASSIGNED:
        messages.error(request, "Only an assigned task can be accepted.")
    else:
        task.status = VolunteerTaskStatus.ACCEPTED
        task.save(update_fields=["status", "updated_at"])
        messages.success(request, "Task accepted.")
    return redirect("resources:task_list_my")


@login_required
@require_POST
def task_complete(request, pk):
    """Assigned volunteer completes their own task: accepted → completed only."""
    task = _own_task_or_404(request, pk)
    if task.status != VolunteerTaskStatus.ACCEPTED:
        messages.error(request, "Only an accepted task can be completed.")
    else:
        task.status = VolunteerTaskStatus.COMPLETED
        task.save(update_fields=["status", "updated_at"])
        messages.success(request, "Task completed.")
    return redirect("resources:task_list_my")
