"""Root URL configuration for SafeSphere.

Feature URLconfs are added in their own phases (see docs/URL_MAP.md).
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from core import views as core_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("disasters.urls")),
    path("", include("reports.urls")),
    path("", include("resources.urls")),
    path("", include("core.urls")),
]

if settings.DEBUG and "debug_toolbar" in settings.INSTALLED_APPS:
    urlpatterns += [path("__debug__/", include("debug_toolbar.urls"))]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = core_views.error_404
handler403 = core_views.error_403
handler500 = core_views.error_500
