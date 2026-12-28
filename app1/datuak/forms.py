"""Administrazio-paneleko formularioak."""
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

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
