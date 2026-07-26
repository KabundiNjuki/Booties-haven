from django.contrib import admin
from .models import CartItem, Order, OrderItem, Review


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "size", "quantity", "updated_at")
    search_fields = ("user__email", "product__name")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "product_name", "size", "quantity", "price")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "phone", "payment_method", "status", "total", "created_at")
    list_filter = ("status", "payment_method", "pickup")
    search_fields = ("full_name", "phone", "email")
    readonly_fields = ("user", "full_name", "phone", "email", "address", "pickup", "notes",
                        "payment_method", "total", "created_at")
    inlines = [OrderItemInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("product__name", "user__email", "comment_text")
