from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .dashboard import dashboard_context, site_counts


def home(request):
    """Public landing page with site-wide ORM counts only (no personal data)."""
    return render(request, "home.html", {"counts": site_counts()})


@login_required
def dashboard(request):
    """Protected, role-aware dashboard driven entirely by ORM queries."""
    return render(request, "dashboard.html", dashboard_context(request.user))


def error_404(request, exception):
    return render(request, "404.html", status=404)


def error_403(request, exception):
    return render(request, "403.html", status=403)


def error_500(request):
    return render(request, "500.html", status=500)
