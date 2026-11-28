from django import forms

from .models import Resource, VolunteerProfile


class ResourceForm(forms.ModelForm):
    """Admin form. validators on capacity and contact_number come from the model."""

    class Meta:
        model = Resource
        fields = (
            "name",
            "resource_type",
            "district",
            "address",
            "contact_number",
            "availability_status",
            "availability_notes",
            "capacity",
            "latitude",
            "longitude",
        )


class VolunteerProfileForm(forms.ModelForm):
    """Create or update the signed-in volunteer's single profile."""

    class Meta:
        model = VolunteerProfile
        fields = ("skills", "availability", "preferred_district", "phone", "bio")
