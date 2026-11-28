from django.contrib import admin

from .models import DamageReport, EmergencyReport, HazardReport, HelpRequest


@admin.register(EmergencyReport)
class EmergencyReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "disaster_type",
        "reporter",
        "location",
        "severity",
        "contact_phone",
        "is_sos",
        "status",
        "created_at",
    )
    list_filter = ("is_sos", "status", "severity", "disaster_type", "district")
    search_fields = ("title", "description", "location", "contact_phone", "reporter__username")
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
        "contact_phone",
        "status",
    )
    list_filter = ("status", "category", "severity", "district")
    search_fields = ("description", "location", "contact_phone", "requester__username")


@admin.register(HazardReport)
class HazardReportAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "category", "reporter", "severity", "district", "status", "created_at")
    list_filter = ("status", "category", "severity", "district")
    search_fields = ("title", "description", "location", "reporter__username")


@admin.register(DamageReport)
class DamageReportAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "reporter", "district", "severity", "status", "created_at")
    list_filter = ("status", "category", "severity", "district")
    search_fields = ("description", "location", "reporter__username", "disaster__name")
