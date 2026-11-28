from django.urls import path

from . import views

app_name = "disasters"

urlpatterns = [
    # Public
    path("disasters/", views.disaster_list, name="disaster_list"),
    path("disasters/<int:pk>/", views.disaster_detail, name="disaster_detail"),
    path("alerts/", views.alert_list, name="alert_list"),
    path("alerts/<int:pk>/", views.alert_detail, name="alert_detail"),
    path("guides/", views.guide_list, name="guide_list"),
    path("guides/<slug:slug>/", views.guide_detail, name="guide_detail"),
    path("alerts/dismiss/", views.alert_dismiss, name="alert_dismiss"),
    path("alerts/preferred-location/", views.preferred_location, name="preferred_location"),
    # Admin-only CRUD
    path("disasters/new/", views.disaster_create, name="disaster_create"),
    path("disasters/<int:pk>/edit/", views.disaster_update, name="disaster_update"),
    path("disasters/<int:pk>/delete/", views.disaster_delete, name="disaster_delete"),
    path("alerts/new/", views.alert_create, name="alert_create"),
    path("alerts/<int:pk>/edit/", views.alert_update, name="alert_update"),
    path("alerts/<int:pk>/delete/", views.alert_delete, name="alert_delete"),
]
