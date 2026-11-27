from django import forms

from .models import Alert, Disaster


class DisasterForm(forms.ModelForm):
    class Meta:
        model = Disaster
        fields = (
            "name",
            "disaster_type",
            "district",
            "location",
            "description",
            "severity",
            "status",
            "start_date",
            "end_date",
        )
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }


class AlertForm(forms.ModelForm):
    class Meta:
        model = Alert
        fields = (
            "disaster",
            "title",
            "message",
            "affected_location",
            "instructions",
            "severity",
            "status",
        )
