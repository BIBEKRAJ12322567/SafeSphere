from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from config.choices import PUNJAB_DISTRICTS, Role

from .models import Profile

# Admin must never be selectable at signup (FR-1.2).
SIGNUP_ROLES = (
    (Role.CITIZEN, "Citizen"),
    (Role.VOLUNTEER, "Volunteer"),
)


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=SIGNUP_ROLES, label="Register as")
    phone = forms.CharField(max_length=15, required=False)
    address = forms.CharField(max_length=255, required=False)
    district = forms.ChoiceField(choices=PUNJAB_DISTRICTS, required=False)

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "password1",
            "password2",
            "role",
            "phone",
            "address",
            "district",
        )

    @transaction.atomic
    def save(self, commit=True):
        """Create User and Profile together; signal supplies the Profile (NFR-R2)."""
        user = super().save(commit=commit)
        if commit:
            profile = Profile.objects.get(user=user)
            profile.role = self.cleaned_data["role"]
            profile.phone = self.cleaned_data["phone"]
            profile.address = self.cleaned_data["address"]
            profile.district = self.cleaned_data["district"]
            profile.save()
        return user


class ProfileForm(forms.Form):
    email = forms.EmailField()
    phone = forms.CharField(max_length=15, required=False)
    address = forms.CharField(max_length=255, required=False)
    district = forms.ChoiceField(choices=PUNJAB_DISTRICTS, required=False)
