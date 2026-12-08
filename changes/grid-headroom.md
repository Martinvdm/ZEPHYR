### Netruimte en zonoverschot als sensor

SPEC-zephyr-control Z4.
- `sensor.zephyr_grid_headroom`: hoeveel er nu nog van het net bij mag binnen de hoofdzekering (per fase), de maximale netafname en het piekdoel, na het huis en de accu's. Per fase als attribuut.
- `sensor.zephyr_solar_surplus`: de zon die het huis nu niet gebruikt (wat teruggaat plus wat de accu's ervan laden).
- `binary_sensor.zephyr_negative_price`: aan zolang de terugleverprijs van dit kwartier negatief is.
- Bedoeld voor ZEPHYR Control (laadpaal) en eigen automations; zie `docs/API.md`.
