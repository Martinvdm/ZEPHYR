### Accu: off-grid-stopcontact op de setkaart (M6)
- Meldt een set het off-grid-stopcontact (`gridOffMode`), dan staat op de setkaart een regel met Aan/Uit en het vermogen nu. Na een klik "Wacht op de set…"; neemt de set het niet over, dan een melding. Levert het stopcontact stroom, dan staat erbij dat de set niet in standby gaat. In schaduwmodus en zonder beheerdersrechten is het alleen te zien.
- Gebruikt het veld `offgrid` in `zephyr/sets` en het commando `zephyr/sets/offgrid` (backend: OPDRACHT-offgrid-paneel-data). Zonder dat veld blijft de regel weg.
