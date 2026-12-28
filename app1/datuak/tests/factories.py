"""Testetarako datuak sortzen dituzten factory-ak (factory_boy + Faker)."""
import factory
from django.contrib.auth.models import User
from factory.django import DjangoModelFactory

from datuak import models


class IkasleaFactory(DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"ikaslea{n}@example.com")


class AdministratzaileaFactory(IkasleaFactory):
    username = factory.Sequence(lambda n: f"admin{n}")
    is_staff = True
    is_superuser = True


class KontzeptuaFactory(DjangoModelFactory):
    class Meta:
        model = models.Kontzeptua

    kodea = factory.Sequence(lambda n: f"kontzeptua_{n}")
    izena = factory.Faker("word")


class IturriaFactory(DjangoModelFactory):
    class Meta:
        model = models.Iturria

    kodea = factory.Sequence(lambda n: f"iturria_{n}")
    izena = factory.Faker("company")
    url = factory.Faker("url")


class LurraldeaFactory(DjangoModelFactory):
    class Meta:
        model = models.Lurraldea

    kodea = factory.Sequence(lambda n: f"L{n}")
    izena = factory.Faker("country")
    maila = models.Lurraldea.Maila.HERRIALDEA


class AdierazleaFactory(DjangoModelFactory):
    """Deskargatutako adierazle bat; kalkulatua izateko, pasatu kalkulua."""

    class Meta:
        model = models.Adierazlea

    kontzeptua = factory.SubFactory(KontzeptuaFactory)
    kodea = factory.Sequence(lambda n: f"adierazlea_{n}")
    izena = factory.Faker("sentence", nb_words=3)
    iturria = factory.SubFactory(IturriaFactory)
    unitatea = "%"
    maiztasuna = models.Adierazlea.Maiztasuna.URTEKOA
    mota = models.Adierazlea.Mota.TASA


class BalioaFactory(DjangoModelFactory):
    class Meta:
        model = models.Balioa

    adierazlea = factory.SubFactory(AdierazleaFactory)
    lurraldea = factory.SubFactory(LurraldeaFactory)
    aldia = "2025"
    balioa = factory.Faker("pydecimal", left_digits=3, right_digits=2)


class InportazioaFactory(DjangoModelFactory):
    class Meta:
        model = models.Inportazioa

    iturria = factory.SubFactory(IturriaFactory)
    modua = models.Inportazioa.Modua.INKREMENTALA
    egoera = models.Inportazioa.Egoera.ONDO


class TxatKontsultaFactory(DjangoModelFactory):
    class Meta:
        model = models.TxatKontsulta

    erabiltzailea = factory.SubFactory(IkasleaFactory)
    galdera = factory.Faker("sentence")
