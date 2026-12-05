from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("map/", views.live_map, name="live_map"),
    path("map/data/", views.live_map_data, name="live_map_data"),
    path("notifications/", views.notification_list, name="notification_list"),
    path("notifications/<int:pk>/read/", views.notification_read, name="notification_read"),
    path("notifications/mark-all-read/", views.notification_mark_all, name="notification_mark_all"),
    path("notifications/unread-count/", views.notification_unread_count, name="notification_unread_count"),
]
