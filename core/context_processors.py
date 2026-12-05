"""Small site-wide values available in every template."""


def site_context(request):
    unread_count = 0
    if getattr(request, "user", None) and request.user.is_authenticated:
        from .models import Notification

        unread_count = Notification.objects.filter(
            recipient=request.user, is_read=False
        ).count()
    return {
        "site_name": "SafeSphere",
        "site_tagline": "Prepare. Respond. Recover.",
        "safety_notice": (
            "SafeSphere does not replace official emergency services. "
            "In India, call 112 for immediate help."
        ),
        "unread_notifications_count": unread_count,
    }
