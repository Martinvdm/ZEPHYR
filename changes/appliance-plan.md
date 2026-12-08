### ZEPHYR Control: apparaten opvragen, gekozen start en kosten, proefplan

- Nieuwe actie `zephyr.get_appliances`: de geplande apparaten met hun vaste id, soort en profiel (kWh, minuten, geleerd of standaard).
- `zephyr.plan_appliance` antwoordt nu ná het plannen met de gekozen start, het einde, de kosten, de kosten bij nu starten, de besparing en het geschatte aandeel uit eigen zon. De oude velden blijven zoals ze waren.
- Met `preview: true` rekent `plan_appliance` alleen: zelfde antwoord, maar er wordt niets gepland.
- `zephyr.get_plan` heeft een sectie `appliances` met de geplande runs; het event `zephyr_appliance_plan_changed` meldt als de start of de kosten van een run veranderen of een run verdwijnt.
- Contract: features `list_appliances`, `appliance_plan` en `appliance_preview` (`docs/API.md`).
