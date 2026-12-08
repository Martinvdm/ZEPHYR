### ZEPHYR Control: verbruiker aanmelden en zijn stand doorgeven

- Nieuwe actie `zephyr.register_load`: een apparaat dat ZEPHYR Control stuurt (laadpaal, warmtepomp, boiler) wordt een grote verbruiker in ZEPHYR, met de standaard *niet uit de accu* van zijn soort. Heb je hetzelfde apparaat al in het paneel (zelfde energieteller), dan wordt er niets toegevoegd en gebruikt Control dat id. Een aanmelding die niets verandert, herlaadt ZEPHYR niet.
- `zephyr.unregister_load` haalt alleen weg wat Control heeft aangemeld; verbruikers uit het paneel blijven.
- Het event `zephyr_control_state` (aan, gepauzeerd, uit, geblokkeerd; door Control, de gebruiker of iets anders) staat in `zephyr.get_plan` → `control`, in de diagnose en als attributen `control_state`/`control_by` op de entiteiten van een flexibele verbruiker.
- Opslaan in het paneel houdt het id en de markering van een verbruiker van Control.
- Contract: feature `register_load` (`docs/API.md`).
