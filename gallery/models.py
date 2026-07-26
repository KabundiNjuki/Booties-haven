import os
import uuid

from django.db import models


def _hero_image_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower() or ".jpg"
    return f"hero/{uuid.uuid4().hex[:10]}{ext}"


class HeroSlide(models.Model):
    """A single slide in the homepage hero banner. Managed from the admin so
    marketing can swap images/copy without touching code."""

    title = models.CharField(max_length=150)
    kicker = models.CharField(
        max_length=60, blank=True, default="Welcome",
        help_text="Small pill of text above the title, e.g. 'New Drop'.",
    )
    subtitle = models.CharField(max_length=255, blank=True)
    image = models.ImageField(upload_to=_hero_image_path)
    cta_text = models.CharField(max_length=40, blank=True, default="Shop Now")
    cta_url = models.CharField(
        max_length=255, blank=True,
        help_text="Where the button links to, e.g. /shop/ or a category URL. Leave blank to hide the button.",
    )
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "created_at"]

    def __str__(self):
        return self.title
