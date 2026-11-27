from django.contrib import admin

from .models import Alert, Disaster, SafetyGuide


@admin.register(Disaster)
class DisasterAdmin(admin.ModelAdmin):
    list_display = ("name", "disaster_type", "district", "severity", "status", "start_date")
    list_filter = ("status", "severity", "disaster_type", "district")
    search_fields = ("name", "location", "description")
    date_hierarchy = "created_at"


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("title", "disaster", "severity", "status", "created_at")
    list_filter = ("status", "severity", "disaster__disaster_type")
    search_fields = ("title", "message", "disaster__name")


@admin.register(SafetyGuide)
class SafetyGuideAdmin(admin.ModelAdmin):
    list_display = ("title", "disaster_type", "updated_at")
    list_filter = ("disaster_type",)
    search_fields = ("title", "content")
