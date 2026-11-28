from django.contrib import admin

from .models import Resource, VolunteerProfile, VolunteerTask


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "resource_type",
        "district",
        "availability_status",
        "capacity",
        "contact_number",
        "updated_at",
    )
    list_filter = ("resource_type", "district", "availability_status")
    search_fields = ("name", "address", "contact_number", "availability_notes")


@admin.register(VolunteerProfile)
class VolunteerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "availability", "preferred_district", "phone", "updated_at")
    list_filter = ("availability", "preferred_district")
    search_fields = ("user__username", "user__email", "skills", "phone")


@admin.register(VolunteerTask)
class VolunteerTaskAdmin(admin.ModelAdmin):
    list_display = ("id", "volunteer", "help_request", "status", "assigned_by", "assigned_at")
    list_filter = ("status",)
    search_fields = (
        "volunteer__user__username",
        "help_request__description",
        "assigned_by__username",
    )
