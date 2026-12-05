from django import forms

from django.contrib.auth import get_user_model

from config.choices import HelpRequestStatus

from reports.models import HelpRequest

from .models import Resource, VolunteerProfile, VolunteerTask


class ResourceForm(forms.ModelForm):
    """Admin form. validators on capacity and contact_number come from the model."""

    occupied_capacity = forms.IntegerField(min_value=0, required=False, initial=0)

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
            "occupied_capacity",
            "latitude",
            "longitude",
        )

    def clean_occupied_capacity(self):
        return self.cleaned_data.get("occupied_capacity") or 0


class VolunteerProfileForm(forms.ModelForm):
    """Create or update the signed-in volunteer's single profile."""

    class Meta:
        model = VolunteerProfile
        fields = ("skills", "availability", "preferred_district", "phone", "bio")


class TaskAssignForm(forms.Form):
    """Admin picks one open request and one or more volunteer profiles."""

    help_request = forms.ModelChoiceField(
        queryset=HelpRequest.objects.exclude(status=HelpRequestStatus.FULFILLED)
    )
    volunteers = forms.ModelMultipleChoiceField(
        queryset=VolunteerProfile.objects.select_related("user"),
        label="Volunteers (select one or more)",
    )

    def clean_volunteers(self):
        volunteers = self.cleaned_data["volunteers"]
        if not volunteers:
            raise forms.ValidationError("Select at least one volunteer.")
        return volunteers
