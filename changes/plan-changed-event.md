### Flexibel verbruik: een event en entiteiten per verbruiker

SPEC-zephyr-control Z3.
- Event `zephyr_plan_changed` zodra de blokken van een flexibele verbruiker verschuiven, en als hij gewist of verlopen is; niet bij een nieuw plan dat ze gelijk laat.
- Per flexibele verbruiker `sensor.zephyr_<verbruiker>_target_power` (het geplande vermogen in dit kwartier, met de blokken als attribuut) en `binary_sensor.zephyr_<verbruiker>_run_now`. Een automation of ZEPHYR Control kan daar alleen al op schakelen.
