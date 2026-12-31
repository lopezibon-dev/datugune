"""DatuGune-ren datu-eredua (ikus docs/datu-eredua.md).

Erabiltzailea eta Token ez daude hemen: Django-renak eta DRF-renak dira.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Kontzeptua(models.Model):
    """Gauza bera neurtzen duten adierazleak taldekatzen ditu."""

    kodea = models.CharField(max_length=50, unique=True)
    izena = models.CharField(max_length=150)
    deskribapena = models.TextField(blank=True)

    class Meta:
        verbose_name = "kontzeptua"
        verbose_name_plural = "kontzeptuak"
        ordering = ["izena"]

    def __str__(self):
        return self.izena


class Iturria(models.Model):
    """Datu-iturria (Eurostat, INE), bere lizentzia eta aipamenarekin."""

    kodea = models.CharField(max_length=50, unique=True)
    izena = models.CharField(max_length=150)
    url = models.URLField("URLa")
    lizentzia = models.CharField(max_length=255, blank=True)
    aipamena = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "iturria"
        verbose_name_plural = "iturriak"
        ordering = ["izena"]

    def __str__(self):
        return self.izena


class Lurraldea(models.Model):
    """EB27, herrialdeak eta Espainiako erkidegoak. Kodea NUTS kodea da."""

    class Maila(models.TextChoices):
        EB = "eb", "Europar Batasuna"
        HERRIALDEA = "herrialdea", "Herrialdea"
        ERKIDEGOA = "erkidegoa", "Autonomia-erkidegoa"

    kodea = models.CharField(max_length=20, unique=True)
    izena = models.CharField(max_length=150)
    maila = models.CharField(max_length=20, choices=Maila.choices)

    class Meta:
        verbose_name = "lurraldea"
        verbose_name_plural = "lurraldeak"
        ordering = ["izena"]

    def __str__(self):
        return self.izena


class Adierazlea(models.Model):
    """Serie bat: «adierazle berri bat = errenkada berri bat»."""

    class Maiztasuna(models.TextChoices):
        URTEKOA = "urtekoa", "Urtekoa"
        HIRUHILEKOA = "hiruhilekoa", "Hiruhilekoa"
        HILEKOA = "hilekoa", "Hilekoa"

    class Mota(models.TextChoices):
        MAILA = "maila", "Maila"
        INDIZEA = "indizea", "Indizea"
        TASA = "tasa", "Tasa"

    class Sexua(models.TextChoices):
        GUZTIRA = "guztira", "Guztira"
        EMAKUMEAK = "emakumeak", "Emakumeak"
        GIZONAK = "gizonak", "Gizonak"

    kontzeptua = models.ForeignKey(Kontzeptua, on_delete=models.PROTECT, related_name="adierazleak")
    kodea = models.CharField(max_length=50, unique=True)
    izena = models.CharField(max_length=150)
    iturria = models.ForeignKey(Iturria, on_delete=models.PROTECT, related_name="adierazleak")
    dataset_kodea = models.CharField(
        "dataset-kodea", max_length=100, blank=True, help_text="Datu-multzoaren kodea iturrian."
    )
    unitatea = models.CharField(max_length=100)
    maiztasuna = models.CharField(max_length=20, choices=Maiztasuna.choices)
    mota = models.CharField(
        max_length=20, choices=Mota.choices, help_text="Zein eraldaketa onartzen dituen erabakitzen du."
    )
    adina = models.CharField(max_length=50, default="Guztira")
    sexua = models.CharField(max_length=20, choices=Sexua.choices, default=Sexua.GUZTIRA)
    kalkulua = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Kalkulu-funtzioaren izena. Hutsik, iturritik deskargatzen bada.",
    )
    iragazkiak = models.JSONField(
        default=dict, blank=True, help_text="Seriea mugatzen duten dimentsioak, iturriaren kodeekin."
    )

    class Meta:
        verbose_name = "adierazlea"
        verbose_name_plural = "adierazleak"
        ordering = ["izena"]

    def __str__(self):
        return self.izena

    def clean(self):
        """Beste kalkulatu baten jatorria den adierazlea ezin da kalkulatu bihurtu."""
        super().clean()
        if self.kalkulua and self.pk and self.kalkulatuetan.exists():
            raise ValidationError(
                {"kalkulua": "Adierazle hau beste kalkulatu baten jatorria da: ezin da kalkulatua izan."}
            )


class AdierazleJatorria(models.Model):
    """Adierazle kalkulatu bat bere jatorrizko adierazle batekin lotzen du."""

    kalkulatua = models.ForeignKey(Adierazlea, on_delete=models.CASCADE, related_name="jatorriak")
    jatorria = models.ForeignKey(Adierazlea, on_delete=models.PROTECT, related_name="kalkulatuetan")

    class Meta:
        verbose_name = "jatorria"
        verbose_name_plural = "jatorriak"
        constraints = [
            models.UniqueConstraint(fields=["kalkulatua", "jatorria"], name="jatorri_bakarra"),
        ]

    def __str__(self):
        return f"{self.kalkulatua} ← {self.jatorria}"

    def clean(self):
        """Kalkulatuek bakarrik dituzte jatorriak, eta jatorriak deskargatuak dira beti."""
        super().clean()
        if self.kalkulatua_id is None and not hasattr(self, "kalkulatua"):
            return
        if not self.kalkulatua.kalkulua:
            raise ValidationError("Kalkulatuek bakarrik izan ditzakete jatorriak: bete «kalkulua» eremua.")
        if self.jatorria_id and self.jatorria.kalkulua:
            raise ValidationError({"jatorria": "Jatorria ezin da beste adierazle kalkulatu bat izan."})


class Balioa(models.Model):
    """Adierazle, lurralde eta aldi bakoitzeko balio bat."""

    adierazlea = models.ForeignKey(Adierazlea, on_delete=models.PROTECT, related_name="balioak")
    lurraldea = models.ForeignKey(Lurraldea, on_delete=models.PROTECT, related_name="balioak")
    aldia = models.CharField(max_length=10, help_text="2026, 2026-Q4 edo 2026-11.")
    balioa = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        verbose_name = "balioa"
        verbose_name_plural = "balioak"
        ordering = ["adierazlea", "lurraldea", "aldia"]
        constraints = [
            models.UniqueConstraint(fields=["adierazlea", "lurraldea", "aldia"], name="balio_bakarra"),
        ]

    def __str__(self):
        return f"{self.adierazlea} · {self.lurraldea} · {self.aldia}"


class Inportazioa(models.Model):
    """Inportazio baten erregistroa."""

    class Modua(models.TextChoices):
        INKREMENTALA = "inkrementala", "Inkrementala"
        OSOA = "osoa", "Osoa"

    class Egoera(models.TextChoices):
        ONDO = "ondo", "Ondo"
        ERROREA = "errorea", "Errorea"

    data = models.DateTimeField(auto_now_add=True)
    iturria = models.ForeignKey(Iturria, on_delete=models.PROTECT, related_name="inportazioak")
    modua = models.CharField(max_length=20, choices=Modua.choices)
    egoera = models.CharField(max_length=20, choices=Egoera.choices)
    errenkada_kopurua = models.PositiveIntegerField("errenkada kopurua", default=0)

    class Meta:
        verbose_name = "inportazioa"
        verbose_name_plural = "inportazioak"
        ordering = ["-data"]

    def __str__(self):
        return f"{self.iturria} · {self.data:%Y-%m-%d %H:%M}"


class Ezarpenak(models.Model):
    """app1-en ezarpenak, administratzaileak aldatzekoak. Errenkada bakarra (pk=1), eta zutabe bat ezarpen bakoitzeko."""

    txat_eguneko_muga = models.PositiveIntegerField(
        "txataren eguneko galdera-muga",
        default=5,
        validators=[MinValueValidator(1)],
        help_text="Ikasle bakoitzak egunean txatbotari egin diezazkiokeen galderak.",
    )

    class Meta:
        verbose_name = "ezarpenak"
        verbose_name_plural = "ezarpenak"

    def __str__(self):
        return "Ezarpenak"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def lortu(cls):
        """Ezarpenen errenkada. Lehen aldian, balio lehenetsiekin sortzen da."""
        return cls.objects.get_or_create(pk=1)[0]


class TxatKontsulta(models.Model):
    """Txatbotari egindako galdera baten erregistroa."""

    erabiltzailea = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="txat_kontsultak"
    )
    galdera = models.TextField()
    sql_kodea = models.TextField("SQL kodea", blank=True)
    emaitza = models.TextField(blank=True)
    erantzun_denbora = models.FloatField("erantzun-denbora (s)", null=True, blank=True)
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "txat-kontsulta"
        verbose_name_plural = "txat-kontsultak"
        ordering = ["-data"]

    def __str__(self):
        return self.galdera[:80]
