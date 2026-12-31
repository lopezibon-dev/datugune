"""Django admin-aren konfigurazioa (EK-11, EK-12, EK-13 eta EK-16)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group, User
from rest_framework.authtoken.models import TokenProxy

from .forms import ErabiltzaileaAldatuForm, IkasleaSortuForm, PasahitzaAldatuForm
from .models import (
    AdierazleJatorria,
    Adierazlea,
    Balioa,
    Ezarpenak,
    Inportazioa,
    Iturria,
    Kontzeptua,
    Lurraldea,
    TxatKontsulta,
)

admin.site.site_header = "DatuGune administrazioa"
admin.site.site_title = "DatuGune"

# MVPan ez dago rol propiorik: is_staff nahikoa da
admin.site.unregister(Group)
admin.site.unregister(User)
# Tokenak ez dira eskuz kudeatzen, ezta panelean erakusten ere
admin.site.unregister(TokenProxy)


@admin.register(User)
class ErabiltzaileaAdmin(UserAdmin):
    """Ikasleak kudeatu: alta, aldatu, desaktibatu eta pasahitza aldatu."""

    form = ErabiltzaileaAldatuForm
    add_form = IkasleaSortuForm
    change_password_form = PasahitzaAldatuForm
    list_display = ["username", "is_active", "is_staff", "last_login"]
    list_filter = ["is_active", "is_staff"]
    search_fields = ["username"]
    filter_horizontal = []
    readonly_fields = ["last_login", "date_joined"]
    fieldsets = [
        (None, {"fields": ["username", "password"]}),
        ("Baimenak", {"fields": ["is_active", "is_staff", "is_superuser"]}),
        ("Datak", {"fields": ["last_login", "date_joined"]}),
    ]


@admin.register(Kontzeptua)
class KontzeptuaAdmin(admin.ModelAdmin):
    list_display = ["izena", "kodea"]
    search_fields = ["izena", "kodea"]


@admin.register(Iturria)
class IturriaAdmin(admin.ModelAdmin):
    list_display = ["izena", "kodea", "url"]


@admin.register(Lurraldea)
class LurraldeaAdmin(admin.ModelAdmin):
    list_display = ["izena", "kodea", "maila"]
    list_filter = ["maila"]
    search_fields = ["izena", "kodea"]


class JatorriaInline(admin.TabularInline):
    """Kalkulatu baten jatorriak, adierazlearen fitxan bertan."""

    model = AdierazleJatorria
    fk_name = "kalkulatua"
    extra = 0


@admin.register(Adierazlea)
class AdierazleaAdmin(admin.ModelAdmin):
    list_display = ["izena", "kodea", "kontzeptua", "iturria", "maiztasuna", "mota", "kalkulua"]
    list_filter = ["iturria", "maiztasuna", "mota", "kontzeptua"]
    list_select_related = ["kontzeptua", "iturria"]
    search_fields = ["izena", "kodea", "dataset_kodea"]
    inlines = [JatorriaInline]


class SistemakIdatziaAdmin(admin.ModelAdmin):
    """Sistemak idazten dituen taulak: panelean ikusi bakarrik egiten dira."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Balioa)
class BalioaAdmin(SistemakIdatziaAdmin):
    list_display = ["adierazlea", "lurraldea", "aldia", "balioa"]
    list_filter = ["adierazlea", "lurraldea"]
    list_select_related = ["adierazlea", "lurraldea"]
    search_fields = ["aldia"]

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Inportazioa)
class InportazioaAdmin(SistemakIdatziaAdmin):
    list_display = ["data", "iturria", "modua", "egoera", "errenkada_kopurua"]
    list_filter = ["iturria", "modua", "egoera"]
    list_select_related = ["iturria"]

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Ezarpenak)
class EzarpenakAdmin(admin.ModelAdmin):
    """Errenkada bakarra: aldatu bakarrik egiten da."""

    def get_queryset(self, request):
        Ezarpenak.lortu()  # hutsik balego ere, administratzaileak beti ikusten du errenkada
        return super().get_queryset(request)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TxatKontsulta)
class TxatKontsultaAdmin(SistemakIdatziaAdmin):
    """Ezabatu daiteke: bestela, ezin izango litzateke kontsultak dituen ikaslerik ezabatu."""

    list_display = ["data", "erabiltzailea", "galdera", "erantzun_denbora"]
    list_filter = ["data"]
    list_select_related = ["erabiltzailea"]
    search_fields = ["galdera", "erabiltzailea__username"]
