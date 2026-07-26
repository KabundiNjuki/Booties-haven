from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    # login/, signup/, logout/, password reset, email confirmation, and
    # google/login/ all now live under allauth.urls (see the project's
    # booties_haven/urls.py). Only the profile page is project-specific.
    path("profile/", views.profile, name="profile"),
]
