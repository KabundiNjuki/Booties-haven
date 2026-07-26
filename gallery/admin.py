from django.contrib import admin
from django.utils.html import format_html

from .models import HeroSlide


@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ("title", "order", "is_active", "thumb", "created_at")
    list_editable = ("order", "is_active")
    fields = ("title", "kicker", "subtitle", "image", "preview", "cta_text", "cta_url", "order", "is_active")
    readonly_fields = ("preview",)

    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height:40px;border-radius:6px;" />', obj.image.url)
        return "—"
    thumb.short_description = "Image"

    def preview(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="{}" style="max-height:160px;border-radius:8px;" />', obj.image.url)
        return "Upload an image to preview it."
    preview.short_description = "Preview"
