"""Navigation flags for volunteer-only links in the navbar and dashboard."""


def volunteer_nav(request):
    user = request.user
    if not user.is_authenticated:
        return {"show_volunteer_nav": False, "has_volunteer_profile": False}

    has_profile = user.volunteer_profile if hasattr(user, "volunteer_profile") else None
    in_group = user.groups.filter(name="Volunteer").exists()
    return {
        "show_volunteer_nav": bool(has_profile) or in_group,
        "has_volunteer_profile": has_profile is not None,
    }
