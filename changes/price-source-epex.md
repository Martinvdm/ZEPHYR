### EpexPredictor als extra prijsverwachting meten

Er is een nieuwe optie bij de prijzen: **EpexPredictor meten**. [EpexPredictor](https://github.com/b3nn0/EpexPredictor) is een open-source voorspelling van de EPEX-prijs op basis van weer, wind en zon.

Staat de optie aan, dan vraagt ZEPHYR elke 6 uur de verwachting op bij de gratis openbare dienst en bewaart het één run per dag. ZEPHYR meet die met dezelfde maten als jeroen.nl en DynTarNL: gemiddelde fout, scheefheid, volgorde binnen de dag, de goedkoopste en duurste kwartieren, het niveau en de spreiding.

Een nieuwe vergelijking (`compare_all`) zet alle bronnen naast elkaar, op de kwartieren die ze allemaal voorspelden. Na 14 dagen volgt een advies welke bron het beste werkt.

De planner gebruikt EpexPredictor niet. Standaard staat de optie uit: de dienst is gratis, geeft geen garantie en vraagt om redelijk gebruik.
