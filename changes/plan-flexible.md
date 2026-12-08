### Flexibel verbruik plannen (laadpaal, boiler, warmtepompbuffer)

SPEC-zephyr-control Z2.
- Nieuwe actie `zephyr.plan_flexible`: een hoeveelheid energie vóór een tijdstip, met een minimaal en maximaal vermogen (bijvoorbeeld een auto die om 07:00 11 kWh erbij moet hebben). ZEPHYR zet het in de goedkoopste kwartieren binnen de netruimte die het huis overlaat, en plant de accu's ermee: die voeden het niet en laden niet tegelijk boven de netgrens.
- Het antwoord geeft de blokken, de kWh, de kosten en of het gehaald wordt. Het plan (`zephyr.get_plan`) heeft ze onder `flexible`; `zephyr.clear_flexible` haalt een aanvraag weg. Aanvragen blijven bewaard over een herstart.
- Bedoeld voor ZEPHYR Control en eigen automations (zie `docs/API.md`).
