"""REST APIaren URLak (/api/)."""
from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from . import views

app_name = "api"

urlpatterns = [
    path("saioa-hasi/", obtain_auth_token, name="saioa-hasi"),
    path("katalogoa/", views.katalogoa, name="katalogoa"),
    path("lurraldeak/", views.lurraldeak, name="lurraldeak"),
    path("lurraldeak/<str:kodea>/fitxa/", views.lurralde_fitxa, name="lurralde-fitxa"),
    path("balioak/", views.balioak, name="balioak"),
    path("hasiera/", views.hasiera, name="hasiera"),
    path("txat/", views.txat, name="txat"),
]
