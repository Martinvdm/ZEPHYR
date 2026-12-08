### Apparaten hernoemen en verwijderen

- De naam van een apparaat is nu te wijzigen: in het paneel (`zephyr/appliances/update` met `name`) en bij *Opnieuw configureren* in HA. Een naam is 1–40 tekens en uniek; de geleerde runs en het plan blijven bij het apparaat.
- Nieuw: `zephyr/appliances/remove` (met `appliance_id`) verwijdert een apparaat met zijn runs en geplande runs.
- Bij het toevoegen mag de naam leeg blijven: ZEPHYR neemt de naam van de stekker (apparaat of sensor), nooit de entity-id.
