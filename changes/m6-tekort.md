### Accu: set levert minder dan gevraagd, op de setkaart
OPDRACHT-set-vermogen-temperatuur (UI-deel).
- Loopt er een tekortperiode, dan toont de setkaart een oranje vak: "Levert 2,0 kW van 2,4 kW, sinds 17:19", de vermoedelijke oorzaak (te warm met omvormer- en accutemperatuur, bijna leeg, of geen reden) en dat ZEPHYR niet meer vraagt dan de set haalt.
- Zonder lopend tekort, maar wel in de afgelopen 24 uur: één regel met het aantal keren en de laatste periode (tijden, gemiddeld vermogen, oorzaak).
- Leest het veld `shortfall` per set in `zephyr/sets` (zelfde vorm als in de diagnose; backend: OPDRACHT-tekort-paneel-data). Zonder dat veld blijft het weg.
