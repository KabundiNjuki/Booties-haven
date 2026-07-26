from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("callback/", views.payment_callback, name="callback"),
    path("webhook/", views.paystack_webhook, name="webhook"),
    path("retry/<int:order_id>/", views.retry_payment, name="retry"),
]
