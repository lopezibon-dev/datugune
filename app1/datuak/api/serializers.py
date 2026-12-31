"""APIaren serializer-ak: eskaeren parametroak egiaztatu eta ereduak JSONera bihurtu."""
from rest_framework import serializers

from datuak.models import Adierazlea, Lurraldea
from datuak.zerbitzuak.aldiak import formatu_egokia_du
from datuak.zerbitzuak.eraldaketak import BAIMENDUAK, Eraldaketa
from datuak.zerbitzuak.txata import GALDERAREN_LUZERA

GEHIENEZKO_LURRALDEAK = 8


class LurraldeaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lurraldea
        fields = ["kodea", "izena", "maila"]


class TxatEskaeraSerializer(serializers.Serializer):
    """/api/txat/ endpointaren gorputza."""

    galdera = serializers.CharField(max_length=GALDERAREN_LUZERA)


class BalioakEskaeraSerializer(serializers.Serializer):
    """/api/balioak/ endpointaren parametroak. Zerbait gaizki badago, APIak 400 itzultzen du."""

    adierazlea = serializers.SlugRelatedField(
        slug_field="kodea",
        queryset=Adierazlea.objects.all(),
        error_messages={"does_not_exist": "Adierazle hau ez dago katalogoan."},
    )
    lurraldeak = serializers.CharField()
    eraldaketa = serializers.ChoiceField(choices=Eraldaketa.choices, required=False)
    hasiera_aldia = serializers.CharField(required=False)
    amaiera_aldia = serializers.CharField(required=False)

    def validate_lurraldeak(self, testua):
        """«ES21,ES» testua zerrenda bihurtzen du, errepikatuak kenduta."""
        kodeak = list(dict.fromkeys(kodea.strip() for kodea in testua.split(",") if kodea.strip()))
        if not 1 <= len(kodeak) <= GEHIENEZKO_LURRALDEAK:
            raise serializers.ValidationError(f"1 eta {GEHIENEZKO_LURRALDEAK} lurralde artean aukeratu behar dira.")
        ezagunak = set(Lurraldea.objects.filter(kodea__in=kodeak).values_list("kodea", flat=True))
        if set(kodeak) - ezagunak:
            raise serializers.ValidationError("Lurralderen bat ez dago katalogoan.")
        return kodeak

    def validate(self, datuak):
        """Adierazlearen araberakoak: eraldaketa baimendua eta aldien formatua."""
        adierazlea = datuak["adierazlea"]
        eraldaketa = datuak.get("eraldaketa")
        if eraldaketa and eraldaketa not in BAIMENDUAK[adierazlea.mota]:
            raise serializers.ValidationError({"eraldaketa": "Adierazle honek ez du eraldaketa hau onartzen."})
        for eremua in ("hasiera_aldia", "amaiera_aldia"):
            if eremua in datuak and not formatu_egokia_du(datuak[eremua], adierazlea.maiztasuna):
                raise serializers.ValidationError({eremua: "Aldiaren formatua ez dator bat maiztasunarekin."})
        if "hasiera_aldia" in datuak and "amaiera_aldia" in datuak:
            if datuak["hasiera_aldia"] > datuak["amaiera_aldia"]:
                raise serializers.ValidationError({"hasiera_aldia": "Hasiera amaieraren ondoren dago."})
        return datuak
