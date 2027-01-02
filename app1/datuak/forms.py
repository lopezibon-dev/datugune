"""Administrazioko eta Kontrol-paneleko formularioak."""
from django import forms
from django.contrib.auth.forms import AdminPasswordChangeForm, AdminUserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework.authtoken.models import Token

from .zerbitzuak.txat import GALDERAREN_LUZERA

EMAIL_MEZUA = "Ikaslearen erabiltzaile-izena baliozko email bat izan behar da."


def egiaztatu_emaila(izena):
    """Ikaslearen erabiltzaile-izena bere emaila da (NA-01)."""
    try:
        validate_email(izena)
    except ValidationError as errorea:
        raise ValidationError(EMAIL_MEZUA) from errorea


class IkasleaSortuForm(AdminUserCreationForm):
    """Alta: hemen sortutako erabiltzaileak ikasleak dira."""

    def clean_username(self):
        izena = super().clean_username()
        egiaztatu_emaila(izena)
        return izena


class ErabiltzaileaAldatuForm(UserChangeForm):
    """Aldaketa: emaila ikasleei bakarrik eskatzen zaie, ez administratzaileari."""

    def clean(self):
        datuak = super().clean()
        izena = datuak.get("username")
        if izena and not datuak.get("is_staff"):
            try:
                egiaztatu_emaila(izena)
            except ValidationError as errorea:
                self.add_error("username", errorea)
        return datuak


class PasahitzaAldatuForm(AdminPasswordChangeForm):
    """Pasahitza aldatzean, ikaslearen tokena ezabatzen da: berriro saioa hasi behar du (NA-02)."""

    def save(self, commit=True):
        erabiltzailea = super().save(commit)
        Token.objects.filter(user=erabiltzailea).delete()
        return erabiltzailea


class ProbaTxatForm(forms.Form):
    """Kontrol-paneleko Proba-txat: APIaren luzera-muga bera."""

    galdera = forms.CharField(max_length=GALDERAREN_LUZERA, widget=forms.TextInput(attrs={"autocomplete": "off"}))
