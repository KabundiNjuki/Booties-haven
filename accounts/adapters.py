"""Custom allauth adapters.

Our User model only has `email` + `full_name` (no username), so these
adapters exist mainly to:
  1. Keep allauth's signup/login machinery pointed at that shape.
  2. Fill in `full_name` automatically when someone signs up with Google,
     using the name Google hands back.
"""
from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter


class AccountAdapter(DefaultAccountAdapter):
    """Adapter for the email + password flow."""

    def is_open_for_signup(self, request):
        # Public signup stays enabled. Flip to False (or add real logic)
        # if you ever want to gate registrations.
        return True


class SocialAccountAdapter(DefaultSocialAccountAdapter):
    """Adapter for the "Continue with Google" flow."""

    def is_open_for_signup(self, request, sociallogin):
        return True

    def populate_user(self, request, sociallogin, data):
        user = super().populate_user(request, sociallogin, data)
        full_name = data.get("name") or " ".join(
            part for part in (data.get("first_name"), data.get("last_name")) if part
        )
        if full_name:
            user.full_name = full_name
        return user
