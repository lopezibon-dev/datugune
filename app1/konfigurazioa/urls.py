"""app1-en URLak."""
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/osasuna/", views.osasuna, name="osasuna"),
    path("api/", include("datuak.api.urls")),
]
