from django.urls import path
from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),
    path("shop/", views.shop, name="shop"),
    path("about/", views.about, name="about"),
    path("search/suggestions/", views.search_suggestions, name="search_suggestions"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path("product/<slug:slug>/review/", views.submit_review, name="submit_review"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/drawer/", views.cart_drawer, name="cart_drawer"),
    path("cart/add/", views.add_to_cart, name="add_to_cart"),
    path("cart/remove/<str:item_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("product/<slug:slug>/quick-view/", views.quick_view, name="quick_view"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<int:order_id>/confirmation/", views.order_confirmation, name="order_confirmation"),
    path("orders/", views.order_history, name="order_history"),
]
