from django import forms

from config.choices import CheckInStatus

from .models import Alert, Disaster, EmergencyContact, MissingPerson, RecoveryUpdate, SafetyCheckIn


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


class EmergencyContactForm(forms.ModelForm):
    class Meta:
        model = EmergencyContact
        fields = ("user", "name", "phone", "category", "description")


class CheckInForm(forms.Form):
    disaster = forms.ModelChoiceField(queryset=None, label="Active disaster")
    status = forms.ChoiceField(choices=CheckInStatus.choices)
    note = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)

    def __init__(self, *args, active_disasters=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["disaster"].queryset = active_disasters if active_disasters is not None else Disaster.objects.filter(status="active")


class RecoveryUpdateForm(forms.ModelForm):
    class Meta:
        model = RecoveryUpdate
        fields = ("disaster", "title", "message")


class MissingPersonForm(forms.ModelForm):
    class Meta:
        model = MissingPerson
        fields = (
            "full_name",
            "age",
            "district",
            "last_seen_location",
            "description",
            "contact_phone",
            "disaster",
        )
