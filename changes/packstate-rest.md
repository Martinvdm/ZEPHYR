### packState in rust telt niet meer als relaisschakeling

- Bij sets zonder `acStatus` (2400 AC+) telt een packState-wissel bij 0 W met dezelfde limieten niet meer als schakeling van de set. Hij staat wel apart in de tellers (`pack_state_idle`).
- De status springt in rust niet meer tussen *Leveren* en *Vol*: packState geeft alleen de richting als die richting ook gevraagd wordt.
- Diagnose: de laatste 200 packState-wissels met tijd, SOC, vermogen, AC-stand, limieten, *in rust* en *eigen opdracht vlak ervoor* (`pack_state_timeline`).
