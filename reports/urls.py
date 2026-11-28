from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    # Emergency reports. /reports/ is the index requested in Phase 6;
    # /reports/mine/ and /reports/all/ are kept as aliases from URL_MAP.md.
    path("reports/", views.report_list, name="report_list"),
    path("reports/mine/", views.report_list, name="report_mine"),
    path("reports/all/", views.report_list, name="report_list_all"),
    path("reports/new/", views.report_create, name="report_create"),
    path("reports/sos/", views.sos_create, name="sos_create"),
    path("reports/<int:pk>/", views.report_detail, name="report_detail"),
    path("reports/<int:pk>/status/", views.report_status, name="report_status"),
    # Help requests
    path("help/", views.help_list, name="help_list"),
    path("help/new/", views.help_create, name="help_create"),
    path("help/<int:pk>/", views.help_detail, name="help_detail"),
    path("help/<int:pk>/status/", views.help_status, name="help_status"),
]
