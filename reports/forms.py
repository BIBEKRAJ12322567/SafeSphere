from django import forms

from config.choices import DisasterType

from .models import DamageReport, EmergencyReport, HazardReport, HelpRequest


class EmergencyReportForm(forms.ModelForm):
    """Full report form. reporter, is_sos and status are set in the view."""

    class Meta:
        model = EmergencyReport
        fields = (
            "title",
            "disaster_type",
            "district",
            "location",
            "description",
            "severity",
            "contact_phone",
            "latitude",
            "longitude",
            "photo",
            "disaster",
        )
        widgets = {"photo": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png"})}


class SOSForm(forms.Form):
    """Short one-click-style form: location plus an optional note."""

    disaster_type = forms.ChoiceField(choices=DisasterType.choices)
    district = forms.ChoiceField(required=False)
    location = forms.CharField(max_length=255)
    description = forms.CharField(
        label="Note (optional)", widget=forms.Textarea(attrs={"rows": 3}), required=False
    )
    contact_phone = forms.CharField(max_length=15, required=False)
    latitude = forms.DecimalField(max_digits=9, decimal_places=6, required=False)
    longitude = forms.DecimalField(max_digits=9, decimal_places=6, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from config.choices import PUNJAB_DISTRICTS

        self.fields["district"].choices = [("", "Select district")] + list(PUNJAB_DISTRICTS)

    def clean_contact_phone(self):
        from core.validators import validate_phone_number

        phone = self.cleaned_data["contact_phone"]
        validate_phone_number(phone)
        return phone


class HelpRequestForm(forms.ModelForm):
    """Help request form. requester and status are set in the view."""

    class Meta:
        model = HelpRequest
        fields = (
            "category",
            "description",
            "location",
            "district",
            "people_affected",
            "severity",
            "contact_phone",
        )


class HazardReportForm(forms.ModelForm):
    """Citizen hazard report; photo validation comes from the model validator."""

    class Meta:
        model = HazardReport
        fields = (
            "title",
            "category",
            "description",
            "severity",
            "district",
            "location",
            "latitude",
            "longitude",
            "photo",
        )
        widgets = {"photo": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png"})}


class DamageReportForm(forms.ModelForm):
    """Citizen damage report; photo validation comes from the model validator."""

    class Meta:
        model = DamageReport
        fields = (
            "category",
            "description",
            "severity",
            "district",
            "location",
            "disaster",
            "photo",
        )
        widgets = {"photo": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png"})}
