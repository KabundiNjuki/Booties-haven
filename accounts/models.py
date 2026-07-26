import os
import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


def _avatar_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"avatars/{instance.pk}{ext}"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Users require an email address")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        extra.setdefault("is_active", True)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        if password is None:
            raise ValueError("Superusers require a password")
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    """Email + password is the only sign-in method. Kept intentionally
    simple: no third-party providers, no email verification gate -- an
    account is usable the moment it's created."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=150, blank=True)
    profile_picture = models.ImageField(
        upload_to=_avatar_upload_path, blank=True, null=True,
        help_text="Square photos work best.",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    def __str__(self):
        return self.email

    @property
    def display_name(self):
        return self.full_name or self.email

    @property
    def initial(self):
        """Single-letter fallback shown wherever there's no uploaded photo."""
        return (self.display_name or "?")[0].upper()
