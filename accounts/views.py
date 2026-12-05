from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import ProfileForm, SignUpForm


class SafeSphereLoginView(LoginView):
    template_name = "accounts/login.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.pop("site_name", None)
        return context


def signup(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created. Please log in.")
            return redirect("accounts:login")
    else:
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile(request):
    user = request.user
    user_profile = user.profile

    if request.method == "POST":
        form = ProfileForm(request.POST)
        if form.is_valid():
            user.email = form.cleaned_data["email"]
            user.save(update_fields=["email"])
            user_profile.phone = form.cleaned_data["phone"]
            user_profile.address = form.cleaned_data["address"]
            user_profile.district = form.cleaned_data["district"]
            user_profile.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(
            initial={
                "email": user.email,
                "phone": user_profile.phone,
                "address": user_profile.address,
                "district": user_profile.district,
            }
        )

    return render(
        request,
        "accounts/profile.html",
        {"form": form, "profile": user_profile},
    )
