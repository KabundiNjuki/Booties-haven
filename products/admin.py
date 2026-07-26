from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import Category, Brand, Product, ProductImage, ProductSize


class ProductImageInline(admin.StackedInline):
    model = ProductImage
    extra = 1
    fields = ("image", "role", "order", "alt_text", "preview")
    readonly_fields = ("preview",)
    ordering = ("order", "id")

    def preview(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="{}" style="max-height:140px;border-radius:8px;" />', obj.image.url)
        return "Upload an image to preview it."
    preview.short_description = "Preview"


class ProductSizeInline(admin.TabularInline):
    model = ProductSize
    extra = 1
    fields = ("size", "stock", "is_sold_out", "available")
    readonly_fields = ("available",)

    def available(self, obj):
        return obj.available
    available.boolean = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "thumb", "product_count", "created_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    fields = ("name", "slug", "description", "image", "preview")
    readonly_fields = ("preview",)

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = "Products"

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


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "thumb", "created_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    fields = ("name", "slug", "logo", "preview")
    readonly_fields = ("preview",)

    def thumb(self, obj):
        if obj.logo:
            return format_html('<img src="{}" style="max-height:32px;border-radius:6px;" />', obj.logo.url)
        return "—"
    thumb.short_description = "Logo"

    def preview(self, obj):
        if obj.pk and obj.logo:
            return format_html('<img src="{}" style="max-height:120px;border-radius:8px;" />', obj.logo.url)
        return "Upload a logo to preview it."
    preview.short_description = "Preview"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "brand", "regular_price", "current_price",
                    "offer_active", "status", "sold_out_badge", "total_stock", "primary_thumb")
    list_filter = ("status", "offer_active", "category", "brand")
    search_fields = ("name", "sku", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductSizeInline, ProductImageInline]
    fieldsets = (
        (None, {"fields": ("name", "slug", "sku", "category", "brand", "description")}),
        ("Pricing & offers", {"fields": ("regular_price", "offer_price", "offer_active")}),
        ("Status", {"fields": ("status",)}),
    )

    def current_price(self, obj):
        return obj.current_price
    current_price.short_description = "Current price"

    def sold_out_badge(self, obj):
        if obj.is_sold_out:
            return mark_safe('<span style="color:#b00;font-weight:600;">Sold out</span>')
        return mark_safe('<span style="color:#080;">In stock</span>')
    sold_out_badge.short_description = "Sold out?"

    def total_stock(self, obj):
        return obj.total_stock
    total_stock.short_description = "Stock"

    def primary_thumb(self, obj):
        img = obj.primary_image
        if img:
            return format_html('<img src="{}" style="max-height:48px;border-radius:6px;" />', img.image.url)
        return "—"
    primary_thumb.short_description = "Image"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Enforce a single primary image per product.
        primaries = obj.images.filter(is_primary=True)
        if primaries.count() > 1:
            keep = primaries.first()
            primaries.exclude(pk=keep.pk).update(role=ProductImage.Role.SECONDARY, is_primary=False)
        # If no primary is set but images exist, promote the first ordered one.
        if not obj.images.filter(is_primary=True).exists() and obj.images.exists():
            first = obj.images.order_by("order", "id").first()
            first.role = ProductImage.Role.PRIMARY
            first.save(update_fields=["role", "is_primary"])


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("id", "product", "role", "order", "thumb", "created_at")
    list_filter = ("role",)
    search_fields = ("product__name", "alt_text")
    ordering = ("product", "order")

    def thumb(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="max-height:48px;border-radius:6px;" />', obj.image.url)
        return "—"
    thumb.short_description = "Image"


@admin.register(ProductSize)
class ProductSizeAdmin(admin.ModelAdmin):
    list_display = ("product", "size", "stock", "is_sold_out", "available")
    list_filter = ("is_sold_out",)
    search_fields = ("product__name", "size")

    def available(self, obj):
        return obj.available
    available.boolean = True
