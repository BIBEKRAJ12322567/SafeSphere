from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    # Emergency reports. /reports/ is the main index;
    # /reports/mine/ and /reports/all/ are kept as aliases from URL_MAP.md.
    path("reports/", views.report_list, name="report_list"),
    path("reports/mine/", views.report_list, name="report_mine"),
    path("reports/all/", views.report_list, name="report_list_all"),
    path("reports/new/", views.report_create, name="report_create"),
    path("reports/sos/", views.sos_create, name="sos_create"),
    path("reports/export/csv/", views.report_export_csv, name="report_export_csv"),
    path("reports/<int:pk>/", views.report_detail, name="report_detail"),
    path("reports/<int:pk>/status/", views.report_status, name="report_status"),
    # Help requests
    path("help/", views.help_list, name="help_list"),
    path("help/export/csv/", views.help_export_csv, name="help_export_csv"),
    path("help/new/", views.help_create, name="help_create"),
    path("help/<int:pk>/", views.help_detail, name="help_detail"),
    path("help/<int:pk>/status/", views.help_status, name="help_status"),
    # Hazard and damage reports (Should-tier)
    path("hazards/", views.hazard_list, name="hazard_list"),
    path("hazards/new/", views.hazard_create, name="hazard_create"),
    path("hazards/<int:pk>/", views.hazard_detail, name="hazard_detail"),
    path("hazards/<int:pk>/status/", views.hazard_status, name="hazard_status"),
    path("damage/", views.damage_list, name="damage_list"),
    path("damage/new/", views.damage_create, name="damage_create"),
    path("damage/<int:pk>/", views.damage_detail, name="damage_detail"),
    path("damage/<int:pk>/status/", views.damage_status, name="damage_status"),
    # Protected report photos (NFR-S4)
    path("photo/<str:kind>/<int:pk>/", views.report_photo, name="report_photo"),
]
