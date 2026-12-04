### P1 stil bij een vast vermogen: niet meer naar 0 W
- Bij laden uit het net of terugleveren volgens het plan (L en X) regelt ZEPHYR niet op de P1. Een P1-sensor die alleen meldt als de waarde verandert, bleef dan stil, en na 10 s ging de set naar 0 W (en ±2 min later weer aan).
- Nu blijft het vaste vermogen staan tot de P1 60 s stil is (`p1_lost_after`), zolang het rapport van de set vers is, de set ongeveer zijn vermogen doet (50 W of 5 %) en de laatste P1 minstens 500 W onder de netgrens ligt.
- Eerst één proefstap van 30 W richting minder netbelasting (minder laden of minder terugleveren). Meldt de meter zich, dan terug naar het vaste vermogen. Zo niet, dan blijft het vermogen staan tot 60 s (reden `p1_hold_fixed`) en daarna geldt de gewone regel.
- In het logboek `p1_probe` met `fixed: true`. De proef telt mee in `p1_probe_24h` en `reports_on_change_only`. Nul op de meter en leveren aan het huis blijven zoals ze waren.
