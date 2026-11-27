"""Shared status/severity badge filter used by every app.

Usage: {{ report.status|status_badge }}
Colour map lives in config.choices.STATUS_BADGE_CLASSES so every app stays consistent.
"""

from django import template
from django.utils.html import format_html

from config.choices import STATUS_BADGE_CLASSES

register = template.Library()


@register.filter(name="badge_class")
def badge_class(value):
    return STATUS_BADGE_CLASSES.get(str(value).lower(), "secondary")


@register.filter(name="badge_label")
def badge_label(value):
    return str(value).replace("_", " ").title()


@register.filter(name="status_badge")
def status_badge(value):
    """Return a Bootstrap 5 badge. Arguments are escaped by format_html."""
    return format_html(
        '<span class="badge bg-{}">{}</span>',
        badge_class(value),
        badge_label(value),
    )
