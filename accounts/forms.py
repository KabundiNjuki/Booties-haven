from django import forms

from .models import User


class SignupForm(forms.Form):
    """Extra field bolted onto allauth's built-in email/password signup
    form (see ACCOUNT_SIGNUP_FORM_CLASS in settings.py). allauth calls
    .signup() itself once the User has been created."""

    full_name = forms.CharField(
        max_length=150,
        label="Full name",
        widget=forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Jane Doe"}),
    )

    def signup(self, request, user):
        user.full_name = self.cleaned_data["full_name"]
        user.save(update_fields=["full_name"])


class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    profile_picture = forms.ImageField(required=False)

    class Meta:
        model = User
        fields = ["full_name", "profile_picture"]
