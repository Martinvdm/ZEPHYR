### Diagnose: 3,5 dag beslislogboek, en de nieuwe velden van firmware 2.0.5+

- **Langer terugkijken:** het beslislogboek beslaat nu 3,5 dag in plaats van 2, bij dezelfde omvang (±10 MB). Elke regel is kleiner geworden:
  - de modus staat er alleen nog bij als die verandert;
  - lege opdrachten vallen weg;
  - de leeftijd van het rapport staat er alleen bij vanaf 3 s;
  - vermogen en net staan niet meer dubbel in de reden.

  De gebeurtenissen in het paneel vullen die waarden zelf weer aan.
- **Nieuwe velden:** sets op firmware 2.0.5 en later melden velden waarvan de betekenis onbekend is: `chargeAvailPower`, `dischargeAvailPower`, `derateFlag`, `acReverse`, `offGridSurplus` en `reset`. ZEPHYR houdt die nu per set bij, samen met `gridReverse`, `smartMode` en de API-versie. De diagnose (`sets[n].new_fields`) toont per verandering wat de set op dat moment deed, en per waarde hoe lang die gold. ZEPHYR doet er verder niets mee.
