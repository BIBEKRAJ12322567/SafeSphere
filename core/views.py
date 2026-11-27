from django.shortcuts import render


def home(request):
    """Public landing page. Real dashboard statistics are added in Phase 8."""
    return render(request, "home.html")


def error_404(request, exception):
    return render(request, "404.html", status=404)


def error_403(request, exception):
    return render(request, "403.html", status=403)


def error_500(request):
    return render(request, "500.html", status=500)
