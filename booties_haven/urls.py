from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

admin.site.site_header = "Booties Haven Admin"
admin.site.site_title = "Booties Haven Admin"
admin.site.index_title = "Store management"

urlpatterns = [
    path("admin/", admin.site.urls),
    # Our own accounts app (profile/) and allauth (login/, signup/,
    # logout/, password reset, email confirmation, google/login/) share
    # the /accounts/ prefix -- they don't define any overlapping paths.
    path("accounts/", include("accounts.urls")),
    path("accounts/", include("allauth.urls")),
    path("products/", include("products.urls")),
    path("payments/", include("payments.urls")),
    path("", include("store.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) \
  + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
