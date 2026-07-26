from django.contrib.auth.decorators import login_required
from django.shortcuts import render

# Sign in, sign up, sign out, and email verification are all handled by
# django-allauth now (see booties_haven/urls.py -> allauth.urls, and
# templates/account/). This file only keeps the bits that are specific
# to this project: the profile page.
#
# The profile page is read-only: name and photo come from the user's
# Google account at sign-in, so there's nothing to edit here.


@login_required
def profile(request):
    return render(request, "accounts/profile.html")
