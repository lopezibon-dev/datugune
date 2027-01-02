"""app1-en URLak."""
from django.contrib import admin
from django.urls import include, path

from datuak import views as panela

from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("kontrol-panela/", panela.kontrol_panela, name="kontrol-panela"),
    path("kontrol-panela/inportatu/", panela.inportatu, name="kontrol-panela-inportatu"),
    path("api/osasuna/", views.osasuna, name="osasuna"),
    path("api/", include("datuak.api.urls")),
]
