from django.contrib import admin

from .models import EmergencyReport, HelpRequest


@admin.register(EmergencyReport)
class EmergencyReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "reporter",
        "description",
        "location",
        "severity",
        "is_sos",
        "status",
        "created_at",
    )
    list_filter = ("is_sos", "status", "severity", "district")
    search_fields = ("description", "location", "reporter__username")
    date_hierarchy = "created_at"


@admin.register(HelpRequest)
class HelpRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "requester",
        "category",
        "location",
        "people_affected",
        "severity",
        "status",
    )
    list_filter = ("status", "category", "severity", "district")
    search_fields = ("description", "location", "requester__username")
