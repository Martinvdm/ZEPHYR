### Grote verbruikers: soort, niet uit de accu, op buitentemperatuur
OPDRACHT-verbruikers-temperatuur (paneel bij stap 1 en 2, backend 0.8.242 en 0.8.246).
- Per verbruiker een **soort** (Warmtepomp, Airco, Anders); de lijst staat in die volgorde, met een kop per soort als er meer soorten zijn. Een nieuwe warmtepomp staat standaard op buitentemperatuur en mag uit de accu; een airco niet. Alleen een airco heeft een klimaat-entiteit.
- **Niet uit de accu** als schakelaar, met wat het betekent per soort. **Meer tellers** per verbruiker (*+ teller toevoegen*), bijvoorbeeld verwarming en binnenunit van een warmtepomp.
- **Op buitentemperatuur:** stookgrens (10–22 °C, standaard 16), eigen buitentemperatuursensor (leeg = de weerverwachting) en wat ZEPHYR geleerd heeft ("Leert nog: n van 10 koude dagen", of kWh per graaddag en sluimer, gisteren verwacht tegen gemeten, vandaag verwacht), en of het plan ermee rekent.
- Eén keuze **Weerverwachting** onder de lijst (alleen als er een verbruiker op buitentemperatuur staat); standaard automatisch.
- *+ Verbruiker toevoegen* in plaats van *+ Airco toevoegen*; de opmerking over de standen alleen als er een airco is.
- `settings/get` geeft `weather` (gekozen en gebruikte weer-entiteit).
