### Waarom dit plan: ruimte maken voor de zon of een negatieve prijs
- Een leverblok (aan het huis of aan het net) dat er is om ruimte te maken, krijgt een eigen reden in `why`. Het plan zelf verandert niet: dit is alleen uitleg.
- Herkenning met een tegenrekening: het deel van het blok vóór de zon of de negatieve prijs wordt vervangen door vasthouden, alle latere acties blijven gelijk. Past daardoor binnen een dag minstens 0,1 kWh zon niet meer in de accu (teruggeleverd of afgeknepen), of kan er minder geladen worden bij een negatieve inkoopprijs, dan maakt het blok ruimte. Bij beide telt de grootste.
- Nieuwe codes: `deliver_room_solar` en `export_room_solar` met `room_kwh`, `full_at`, `surplus_kwh`, `sell_then`, `solar_from`, `soc_end`; `deliver_room_negative` en `export_room_negative` met `room_kwh`, `neg_from`, `neg_to`, `buy_min`, `soc_end`. De terugleverblokken hebben ook `sell_now` en `gain` (€ tegenover vasthouden, na verlies en slijtage). De velden van `deliver`/`export` blijven erbij.
- `why_notes`: per blok `make_room` met `reason` (`solar` of `negative`), `kwh`, `by` en `at`.
- Diagnose: `make_room` met per dag het aantal blokken en de kWh, plus welke zonverwachting het plan gebruikte. De momentopnamen hebben `make_room_kwh`.
- Met saldering (2026) komt dit vrijwel niet voor; het is voor het voorjaar van 2027.
