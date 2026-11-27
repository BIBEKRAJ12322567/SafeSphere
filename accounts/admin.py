from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "phone", "district", "updated_at")
    list_filter = ("role", "district")
    search_fields = ("user__username", "user__email", "phone")
