from django.conf import settings
from django.db import models


class Notification(models.Model):
    """In-app notification for status updates, critical alerts, and volunteer tasks."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=150)
    message = models.TextField(blank=True)
    link = models.CharField(max_length=255, blank=True)
    level = models.CharField(max_length=20, default="info")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["is_read", "-created_at", "-pk"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"], name="notif_recip_read_idx")
        ]

    def __str__(self):
        return f"{self.recipient.username}: {self.title}"


def notify_user(recipient, title, message="", link="", level="info"):
    """Create a single in-app notification for a user."""
    if not recipient or not getattr(recipient, "pk", None):
        return None
    return Notification.objects.create(
        recipient=recipient,
        title=title[:150],
        message=message,
        link=link[:255],
        level=level,
    )
