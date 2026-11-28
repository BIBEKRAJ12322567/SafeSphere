from django.urls import path

from . import views

app_name = "resources"

urlpatterns = [
    path("resources/", views.resource_list, name="resource_list"),
    path("resources/<int:pk>/", views.resource_detail, name="resource_detail"),
    path("resources/new/", views.resource_create, name="resource_create"),
    path("resources/<int:pk>/edit/", views.resource_update, name="resource_update"),
    path("resources/<int:pk>/delete/", views.resource_delete, name="resource_delete"),
    path("volunteers/register/", views.volunteer_register, name="volunteer_register"),
    path("volunteers/tasks/", views.volunteer_task_list, name="volunteer_task_list"),
]
