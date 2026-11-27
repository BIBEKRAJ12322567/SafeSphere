"""Small site-wide values available in every template."""


def site_context(request):
    return {
        "site_name": "SafeSphere",
        "site_tagline": "Prepare. Respond. Recover.",
        "safety_notice": (
            "SafeSphere does not replace official emergency services. "
            "In India, call 112 for immediate help."
        ),
    }
