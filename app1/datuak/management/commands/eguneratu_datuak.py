"""eguneratu_datuak komandoa: datuak eskuz edo cron-etik inportatzeko (EK-15, EK-17)."""
from django.core.management.base import BaseCommand, CommandError

from datuak.models import Inportazioa
from datuak.zerbitzuak.inportazioa import inportatu_guztiak, karga_osoaren_zain


class Command(BaseCommand):
    help = "Eurostat eta INEko datuak inportatzen ditu: uneko urtea eta aurreko hirurak, edo 20 urte (--osoa)."

    def add_arguments(self, parser):
        parser.add_argument("--osoa", action="store_true", help="Karga osoa: 20 urte, adierazle guztiak.")

    def handle(self, *args, **options):
        modua = Inportazioa.Modua.OSOA if options["osoa"] else Inportazioa.Modua.INKREMENTALA
        inportazioak = inportatu_guztiak(modua)

        for inportazioa in inportazioak:
            self.stdout.write(
                f"{inportazioa.iturria}: {inportazioa.get_egoera_display()} ({inportazioa.errenkada_kopurua} errenkada)"
            )
        if modua == Inportazioa.Modua.INKREMENTALA:
            for adierazlea in karga_osoaren_zain():
                abisua = f"{adierazlea.kodea}: baliorik gabe, karga osoa behar du (--osoa)."
                self.stderr.write(self.style.WARNING(abisua))

        # Errore-kodea itzultzen du, cron-ek hutsegitea ikus dezan
        if not inportazioak:
            raise CommandError("Ez da ezer inportatu: kargatu katalogoa eta exekutatu karga osoa (--osoa).")
        if any(inportazioa.egoera == Inportazioa.Egoera.ERROREA for inportazioa in inportazioak):
            raise CommandError("Iturriren batek huts egin du. Xehetasuna, zerbitzariko erregistroan.")
