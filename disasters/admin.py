from django.contrib import admin

from .models import (
    Alert,
    ChecklistItem,
    Disaster,
    EmergencyContact,
    RecoveryUpdate,
    SafetyCheckIn,
    SafetyGuide,
    UserChecklistProgress,
)


@admin.register(Disaster)
class DisasterAdmin(admin.ModelAdmin):
    list_display = ("name", "disaster_type", "district", "severity", "status", "start_date")
    list_filter = ("status", "severity", "disaster_type", "district")
    search_fields = ("name", "location", "description")
    date_hierarchy = "created_at"


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("title", "disaster", "affected_location", "severity", "status", "created_at")
    list_filter = ("status", "severity", "disaster__disaster_type")
    search_fields = ("title", "message", "instructions", "affected_location", "disaster__name")


@admin.register(SafetyGuide)
class SafetyGuideAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "disaster_type", "updated_at")
    list_filter = ("disaster_type",)
    search_fields = ("title", "slug", "content")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(ChecklistItem)
class ChecklistItemAdmin(admin.ModelAdmin):
    list_display = ("title", "guide", "sort_order", "is_active")
    list_filter = ("is_active", "guide")
    search_fields = ("title", "description", "guide__title")


@admin.register(UserChecklistProgress)
class UserChecklistProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "item", "completed_at")
    list_filter = ("item__guide",)
    search_fields = ("user__username", "item__title")


@admin.register(EmergencyContact)
class EmergencyContactAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "phone", "user", "updated_at")
    list_filter = ("category",)
    search_fields = ("name", "phone", "description", "user__username")


@admin.register(SafetyCheckIn)
class SafetyCheckInAdmin(admin.ModelAdmin):
    list_display = ("user", "disaster", "status", "checked_in_at")
    list_filter = ("status", "disaster")
    search_fields = ("user__username", "disaster__name", "note")


@admin.register(RecoveryUpdate)
class RecoveryUpdateAdmin(admin.ModelAdmin):
    list_display = ("title", "disaster", "created_at")
    list_filter = ("disaster",)
    search_fields = ("title", "message", "disaster__name")
