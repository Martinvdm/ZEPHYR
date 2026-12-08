### Solcast: alle dagen gevonden, ook met Nederlandse entity-id's

- ZEPHYR zoekt de andere dagen van Solcast (vandaag, morgen en dag 3–7 als die aan staan) via het entity-register, niet meer via de naam. Met `…_voorspelling_morgen` of een andere taal staan nu ook de andere dagen in het plan.
- Dubbele periodes (vandaag loopt door in morgen) tellen één keer.
- Een sensor zonder register (YAML/template) blijft werken; de naamregel kent nu ook Nederlands en Duits.
- De instelwizard stelt de morgen-sensor van Solcast ook via het register voor.
- Diagnose: bij `planner.inputs` de gelezen zon-sensoren en `solar_days` (kWh per dag).
- Help-tekst: *Kies één Solcast-sensor (vandaag of morgen); ZEPHYR vindt de andere dagen zelf.*
